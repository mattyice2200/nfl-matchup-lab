"""Keep a record of every pick: frozen at kickoff, graded once the stats are in."""
from datetime import datetime
from zoneinfo import ZoneInfo
ET = ZoneInfo('America/New_York')
RAW = {'Rushing': 'ry', 'Passing': 'py', 'Scoring': 'pts', 'Pass rush': 'sk', 'Takeaways': 'to', 'QB rushing': 'qbr', 'RB rushing': 'rbr', 'RB receiving': 'rbc', 'TE receiving': 'tec', 'WR receiving': 'wrc'}

def picks(td, flags, games):
    """The picks the site is showing now, one row each."""
    out = []
    for r in td:
        if r.get('pick'):
            out.append(dict(key='td ' + r['key'], kind='td', tier=r['pick'], week=r['week'], game=r['game'], player=r['player'], pid=r['key'].split(' ', 1)[1], pos=r['pos'], team=r['team'], opp=r['opp'], chance=r['chance'], fair=r['fair'], result=''))
    g = {x['id']: x for x in games}
    for r in flags:
        if r['repeat'] != 'no':
            continue
        m = g.get(r['game'], {})
        off = r['att'] if r['fam'] not in ('Pass rush', 'Takeaways') else r['dfn']
        bar = (m.get('away_implied') if off == m.get('away') else m.get('home_implied')) if r['fam'] == 'Scoring' else r['att_val']
        if bar is not None:
            out.append(dict(key='mu ' + r['id'], kind='mu', tier=r['strength'], week=r['week'], game=r['game'], fam=r['fam'], team=r['att'], opp=r['dfn'], name=r['att_name'], opp_name=r['dfn_name'], att_rank=r['att_rank'], dfn_rank=r['dfn_rank'], off=off, bar=bar, actual=None, result=''))
    return out

def grade(r, act):
    team = r['off'] if r['kind'] == 'mu' else r['team']
    if f"{r['game']} {team}" not in act['team']:
        return  # nothing new; keep what we have
    r['result'] = ''  # start over each time, so finished stats replace early ones
    r['early'] = r['game'] in act.get('early', [])
    if r['kind'] == 'mu':
        r['actual'] = v = act['team'][f"{r['game']} {r['off']}"][RAW[r['fam']]]
        r['result'] = 'push' if v == r['bar'] else 'hit' if v > r['bar'] else 'miss'
        return
    n = act['td'].get(f"{r['game']} {r['pid']}")
    if n is not None:
        r['result'] = 'hit' if n > 0 else 'miss'
    elif f"{r['week']} {r['team']} {r['player']}" in act['snaps']:
        r['result'] = 'miss'
    elif f"{r['week']} {r['team']}" in act['snap_weeks']:
        r['result'] = 'void'  # did not play on offense

def update(log, td, flags, games, act, now=None):
    now = now or datetime.now(ET)
    ahead = {g['id'] for g in games if datetime.strptime(g['sort'][:15], '%Y-%m-%d%H:%M').replace(tzinfo=ET) > now}
    keep = [r for r in log if r['game'] not in ahead]
    new = [r for r in picks(td, flags, games) if r['game'] in ahead]
    for r in keep:
        grade(r, act)  # again each time, so stat corrections count; the pick itself never changes
    return keep + new
