"""Chance that a player reaches a number, learned from how far real games land from a simple forecast."""
from bisect import bisect_left
from collections import defaultdict
# stat: (column, positions, smallest forecast worth using, lines sportsbooks commonly offer)
STATS = {'rec': ('receptions', ('RB', 'WR', 'TE'), 2, (2, 3, 4, 5, 6, 7, 8)),
         'rcy': ('receiving_yards', ('RB', 'WR', 'TE'), 18, (15, 25, 40, 50, 60, 70, 80, 100)),
         'ry': ('rushing_yards', ('RB', 'QB'), 18, (15, 25, 40, 50, 60, 70, 80, 100)),
         'py': ('passing_yards', ('QB',), 130, (150, 175, 200, 225, 250, 275, 300)),
         'ptd': ('passing_tds', ('QB',), .7, (1, 2, 3))}
num = lambda x: float(x) if x not in ('', 'NA', None) else 0.0

def games(rows):
    """Skill players' games, oldest first."""
    out = [dict(w=int(r['week']), id=r['player_id'], pos=r['position'], t=r['team'], o=r['opponent_team'], g=r['game_id'], **{s: num(r[c[0]]) for s, c in STATS.items()}) for r in rows if r['position'] in ('QB', 'RB', 'WR', 'TE') and num(r['attempts']) + num(r['carries']) + num(r['targets']) > 0]
    return sorted(out, key=lambda r: r['w'])

class Forecast:
    """Season and recent average, nudged by how the opponent does against the position."""
    def __init__(self, past):
        self.allow, self.weeks, self.total = defaultdict(float), defaultdict(set), defaultdict(float)
        for r in past:
            self.weeks[r['o']].add(r['g'])
            for s in STATS:
                self.allow[r['o'], r['pos'], s] += r[s]
                self.total[r['pos'], s] += r[s]
        self.n = sum(len(v) for v in self.weeks.values()) or 1
    def mean(self, h, opp, s):
        v = [r[s] for r in h]
        base = .5 * sum(v) / len(v) + .5 * sum(v[-5:]) / len(v[-5:])
        league = self.total[h[-1]['pos'], s] / self.n
        k = len(self.weeks[opp])
        f = (self.allow[opp, h[-1]['pos'], s] + 8 * league) / (k + 8) / league if league else 1
        return base * f

def walk(rows, first=5):
    """(stat, forecast, what happened, game) for every game, using only earlier weeks."""
    out = defaultdict(list)
    for w in sorted({r['w'] for r in rows if r['w'] >= first}):
        past = [r for r in rows if r['w'] < w]
        hist = defaultdict(list)
        for r in past:
            hist[r['id']].append(r)
        fc = Forecast(past)
        for r in rows:
            h = hist.get(r['id'], ())
            if r['w'] == w and len(h) >= 3:
                for s, (_, pos, least, _l) in STATS.items():
                    if r['pos'] in pos:
                        m = fc.mean(h, r['o'], s)
                        if m >= least * .8:
                            out[s].append((m, r[s], r['g'], r['id'], w))
    return out

class Chance:
    """Of past games with a similar forecast, the share that reached the number."""
    def __init__(self, pairs):
        self.p = {s: sorted((m, a) for m, a, *_ in v) for s, v in pairs.items()}
    def __call__(self, s, m, line, k=500):
        v = self.p[s]
        i = bisect_left(v, (m,))
        lo = max(0, min(i - k // 2, len(v) - k))
        near = v[lo:lo + k]
        if s in ('ptd', 'rec'):
            hit = sum(a >= line for _, a in near)
        else:
            hit = sum(a * m / q >= line for q, a in near)
        return (hit + 1) / (len(near) + 2)
