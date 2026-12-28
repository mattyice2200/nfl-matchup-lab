"""Early stats for games that just ended, from nflverse's raw NFL game files.
Used only until nflverse posts its finished stats for that game, which always replace these."""
import subprocess
from collections import defaultdict
import rds
URL = 'https://github.com/nflverse/nflverse-pbp/releases/download/raw_pbp_{}/{}.rds'
# NFL stat ids -> (column, 'n' to count it or 'y' to add its yards)
IDS = {10: [('carries', 'n'), ('rushing_yards', 'y')], 11: [('carries', 'n'), ('rushing_yards', 'y'), ('rushing_tds', 'n')], 12: [('rushing_yards', 'y')], 13: [('rushing_yards', 'y'), ('rushing_tds', 'n')],
       14: [('attempts', 'n')], 15: [('attempts', 'n'), ('passing_yards', 'y')], 16: [('attempts', 'n'), ('passing_yards', 'y'), ('passing_tds', 'n')], 17: [('passing_yards', 'y')], 18: [('passing_yards', 'y'), ('passing_tds', 'n')],
       19: [('attempts', 'n'), ('passing_interceptions', 'n')], 20: [('sacks_suffered', 'n'), ('sack_yards_lost', 'y')],
       21: [('receptions', 'n'), ('receiving_yards', 'y')], 22: [('receptions', 'n'), ('receiving_yards', 'y'), ('receiving_tds', 'n')], 23: [('receiving_yards', 'y')], 24: [('receiving_yards', 'y'), ('receiving_tds', 'n')],
       106: [('fumbles_lost_total', 'n')], 115: [('targets', 'n')]}

def one(x):
    return x[0] if isinstance(x, list) else x

def tally(blob, home, away, ids):
    """({(team, player id): stats}, {team: stats}, {team: points}) for a finished game.
    ids turns the file's player ids into nflverse's (from the weekly roster file)."""
    d = rds.load(blob)['data']['viewer']['gameDetail']
    if one(d['phase']) not in ('FINAL', 'FINAL_OVERTIME'):
        raise ValueError('game not final')
    side = {one(d['homeTeam']['id']): home, one(d['visitorTeam']['id']): away}
    P, T = defaultdict(lambda: defaultdict(int)), {home: defaultdict(int), away: defaultdict(int)}
    pl = d['plays']
    for s, gone in zip(pl['playStats'], pl['playDeleted']):
        if gone or not isinstance(s, dict) or not s.get('statId'):
            continue
        for sid, yds, team, pid in zip(s['statId'], s['yards'], s['team.id'], s['gsisPlayer.id']):
            t, pid = side.get(team), ids.get(pid)
            for col, how in IDS.get(sid, ()) if t else ():
                v = 1 if how == 'n' else int(yds or 0)
                T[t][col] += v
                if pid:
                    P[t, pid][col] += v
    return P, T, {home: int(one(d['homePointsTotal'])), away: int(one(d['visitorPointsTotal']))}

def fetch(game_id):
    r = subprocess.run(['curl', '-fsSL', '--retry', '2', '-m', '60', URL.format(game_id[:4], game_id)], capture_output=True)
    return r.stdout if r.returncode == 0 else None
