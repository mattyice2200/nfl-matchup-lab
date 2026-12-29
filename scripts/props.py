"""Chance that a player reaches a number.
A forecast comes first (his season and recent form, how often he is thrown to, the defense, the betting line, wind, time off), with weights
fitted on 2015-2025 in props_model.json. The chance is then how often players at his position with a similar
forecast reached that number."""
import json, math, pathlib
from bisect import bisect_left
from collections import defaultdict
# stat: (column, positions, smallest average worth using, lines sportsbooks commonly offer)
STATS = {'rec': ('receptions', ('RB', 'WR', 'TE'), 2, (2, 3, 4, 5, 6, 7, 8)),
         'rcy': ('receiving_yards', ('RB', 'WR', 'TE'), 18, (15, 25, 40, 50, 60, 70, 80, 100)),
         'ry': ('rushing_yards', ('RB', 'QB'), 18, (15, 25, 40, 50, 60, 70, 80, 100)),
         'py': ('passing_yards', ('QB',), 130, (150, 175, 200, 225, 250, 275, 300)),
         'ptd': ('passing_tds', ('QB',), .7, (1, 2, 3))}
MODEL = json.loads(pathlib.Path(__file__).with_name('props_model.json').read_text())
EPS = {'rec': .3, 'rcy': 3, 'ry': 3, 'py': 20, 'ptd': .15}
num = lambda x: float(x) if x not in ('', 'NA', None) else 0.0
clip = lambda x, a, b: max(a, min(b, x))

def games(rows):
    """Skill players' games, oldest first."""
    out = [dict(w=int(r['week']), id=r['player_id'], pos=r['position'], t=r['team'], o=r['opponent_team'], g=r['game_id'], touch=num(r['carries']) + num(r['targets']), tg=num(r['targets']), **{s: num(r[c[0]]) for s, c in STATS.items()}) for r in rows if r['position'] in ('QB', 'RB', 'WR', 'TE') and num(r['attempts']) + num(r['carries']) + num(r['targets']) > 0]
    return sorted(out, key=lambda r: r['w'])

def setting(g, team, wind=None):
    """What the betting line and weather say about a game, for one team. None without a line."""
    if g['spread_line'] in ('', 'NA') or g['total_line'] in ('', 'NA'):
        return None
    home = team == g['home_team']
    spread = num(g['spread_line']) * (1 if home else -1)
    if wind is None:
        wind = num(g['wind']) if g['roof'] == 'outdoors' else 0
    return dict(home=home, spread=spread, implied=(num(g['total_line']) + spread) / 2, wind=wind)

class Forecast:
    def __init__(self):
        self.allow, self.seen, self.total = defaultdict(float), defaultdict(set), defaultdict(float)
    def add(self, rows):
        for r in rows:
            self.seen[r['o']].add(r['g'])
            for s in STATS:
                self.allow[r['o'], r['pos'], s] += r[s]
                self.total[r['pos'], s] += r[s]
        self.n = sum(len(v) for v in self.seen.values()) or 1
        return self
    def mean(self, h, opp, s, at, week):
        """(simple average with the defense, fitted forecast)"""
        pos, v, e = h[-1]['pos'], [r[s] for r in h], EPS[s]
        league = self.total[pos, s] / self.n
        if not league:
            return 0, 0
        k = len(self.seen[opp])
        a = (self.allow[opp, pos, s] / league + 8) / (k + 8)
        avg, l5 = max(0, sum(v) / len(v)), max(0, sum(v[-5:]) / len(v[-5:]))
        t, tg = [r['touch'] for r in h], [r['tg'] for r in h]
        looks = (sum(tg) / len(tg) + sum(tg[-5:]) / len(tg[-5:])) / 2 + .5
        gap = week - h[-1]['w']
        x = (1, math.log(avg + e), math.log(l5 + e) - math.log(avg + e), math.log(a), math.log(clip(at['implied'], 12, 34) / 22.5), clip(at['spread'], -14, 14) / 10,
             at['wind'] >= 15, gap == 2, gap >= 3, at['home'], math.log((sum(t[-3:]) / len(t[-3:]) + 1) / (sum(t) / len(t) + 1)), math.log(looks / 4) if s in ('rec', 'rcy') else 0)
        b = MODEL[s if s in ('py', 'ptd') else pos + s]
        return (avg + l5) / 2 * a, math.exp(sum(p * q for p, q in zip(b, x)))

def walk(rows, info, first=5):
    """(stat, position) -> [(forecast, what happened)] for every game, using only earlier weeks."""
    out, hist, fc = defaultdict(list), defaultdict(list), Forecast()
    weeks = defaultdict(list)
    for r in rows:
        weeks[r['w']].append(r)
    for w in sorted(weeks):
        for r in weeks[w] if w >= first else ():
            h, at = hist.get(r['id'], ()), setting(info[r['g']], r['t'])
            if len(h) >= 3 and at:
                for s, c in STATS.items():
                    if r['pos'] in c[1]:
                        m = fc.mean(h, r['o'], s, at, w)[1]
                        if m >= c[2] * .6:
                            out[s, r['pos']].append((m, r[s]))
        for r in weeks[w]:
            hist[r['id']].append(r)
        fc.add(weeks[w])
    return out

class Chance:
    """Of past games with a similar forecast, the share that reached the number."""
    def __init__(self, pairs):
        self.p = {k: sorted(v) for k, v in pairs.items()}
    def __call__(self, s, pos, m, line, k=200):
        v = self.p[s, pos]
        i = bisect_left(v, (m,))
        near = v[max(0, min(i - k // 2, len(v) - k)):][:k]
        hit = sum(a * m / q + .5 >= line for q, a in near) if s in ('ptd', 'rec') else sum(a * m / q >= line for q, a in near)
        return (hit + 1) / (len(near) + 2)
