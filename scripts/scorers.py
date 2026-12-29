"""Chance that a player scores a rushing or receiving touchdown.
Built from the value of his carries and targets by field position, how much he is on the field (snap counts),
his real touchdowns, last season, the defense, the betting line, wind, time off and injuries.
Weights in scorers_model.json were fitted on 2015-2025, separately for each position."""
import json, math, pathlib
from collections import defaultdict
FILE = pathlib.Path(__file__).with_name('scorers_model.json')
MODEL = json.loads(FILE.read_text()) if FILE.exists() else {}
PRIOR = {'RB': .25, 'WR': .15, 'TE': .13, 'QB': .1}
NAMES = ('one', 'level', 'recent', 'defense', 'implied', 'spread', 'wind', 'home', 'off1', 'off2', 'snap3', 'snap1', 'lsnap', 'touch', 'finish', 'last_x', 'last_early', 'last_finish', 'new', 'questionable', 'vacated')
clip = lambda v, a, b: max(a, min(b, v))
L = lambda v, e=.05: math.log(v + e)
mean = lambda v: sum(v) / len(v)

def games(chances, rate, snaps, pos, teams):
    """One row per skill player per game he was on the field for, oldest first.
    chances: (game, team, player, kind, touchdown, yard line); snaps: {(game, player): (team, share)}; teams: {game: (week, home, away)}"""
    a, tm = defaultdict(lambda: [0., 0, 0, 0, 0]), {}
    for g, t, p, k, td, y in chances:
        z = a[g, p]; z[0] += rate.get(k, 0); z[1] += td; z[2] += 1; z[3] += y <= 10; z[4] += k[:2] == 'pe'; tm[g, p] = t
    known = {g for g, _ in snaps}
    out = []
    for key in set(a) | set(snaps):
        g, p = key
        if pos.get(p) not in PRIOR or g not in teams:
            continue
        t = snaps[key][0] if key in snaps else tm[key]
        w, home, away = teams[g]
        x = a.get(key, (0., 0, 0, 0, 0))
        # None: snap counts for that game are not out yet
        share = snaps[key][1] if key in snaps else .3 if g in known else None
        out.append(dict(w=w, id=p, pos=pos[p], t=t, o=away if t == home else home, g=g, x=x[0], td=x[1], n=x[2], i10=x[3], ez=x[4], snap=share))
    return sorted(out, key=lambda r: (r['w'], r['g'], r['id']))

def last_season(rows):
    h = defaultdict(list)
    for r in rows:
        h[r['id']].append(r)
    return {i: (mean([r['x'] for r in v]), mean([r['td'] for r in v])) for i, v in h.items()}

class Scorer:
    def __init__(self, prev):
        self.prev, self.h, self.team = prev, defaultdict(list), {}
        self.allow, self.seen, self.total = defaultdict(float), defaultdict(set), defaultdict(float)
    def add(self, rows):
        for r in rows:
            h = self.h[r['id']]
            if r['snap'] is None:
                r = dict(r, snap=h[-1]['snap'] if h else .4)
            h.append(r); self.team[r['id']] = r['t']
            self.allow[r['o'], r['pos']] += r['x']; self.total[r['pos']] += r['x']; self.seen[r['o']].add(r['g'])
        return self
    def defense(self, opp, pos):
        m = self.total[pos] / (sum(len(v) for v in self.seen.values()) or 1)
        return (self.allow[opp, pos] + 6 * m) / (len(self.seen[opp]) + 6) / m if m else 1
    def vacated(self, i, team, pos, week, out):
        """Scoring chances usually had by teammates at his position who are ruled out."""
        v = 0
        for p in out:
            h = self.h.get(p)
            if h and p != i and h[-1]['t'] == team and h[-1]['pos'] == pos and week - h[-1]['w'] <= 2:
                v += mean([r['x'] for r in h[-5:]])
        return v
    def features(self, i, opp, at, week, questionable=False, out=()):
        h = self.h[i]; l5 = h[-5:]; pos = h[-1]['pos']
        x, x5, td = mean([r['x'] for r in h]), mean([r['x'] for r in l5]), sum(r['td'] for r in h)
        s1, s3 = h[-1]['snap'], mean([r['snap'] for r in h[-3:]])
        new = i not in self.prev
        px, ptd = self.prev.get(i, (PRIOR[pos] * .6,) * 2)
        gap = week - h[-1]['w']
        return (1, L((x + x5) / 2), L(x5) - L(x), math.log(self.defense(opp, pos)), math.log(clip(at['implied'], 12, 34) / 22.5), clip(at['spread'], -14, 14) / 10, at['wind'] >= 12, at['home'], gap == 2, gap >= 3,
                s3, s1, L(s3), L(mean([r['n'] for r in l5]), 1), L((td + 3 * x) / (len(h) + 3)) - L(x), L(px), L(px) * 3 / len(h), L(ptd) - L(px), new, questionable, math.log1p(3 * self.vacated(i, h[-1]['t'], pos, week, out)))
    def chance(self, i, opp, at, week, questionable=False, out=()):
        b = MODEL['weights'][self.h[i][-1]['pos']]
        z = sum(p * q for p, q in zip(b, self.features(i, opp, at, week, questionable, out)))
        return 1 / (1 + math.exp(-z))

def walk(rows, prev, setting, hurt, first=4):
    """(row, features, scorer) for every game with at least two before it, using only earlier weeks.
    hurt: {(week, player): injury status}"""
    s, weeks = Scorer(prev), defaultdict(list)
    for r in rows:
        weeks[r['w']].append(r)
    for w in sorted(weeks):
        out = [p for (k, p), st in hurt.items() if k == w and st in ('Out', 'Doubtful')]
        for r in weeks[w] if w >= first else ():
            at = setting(r)
            if at and len(s.h.get(r['id'], ())) >= 2:
                yield r, s.features(r['id'], r['o'], at, w, hurt.get((w, r['id'])) == 'Questionable', out), s
        s.add(weeks[w])
