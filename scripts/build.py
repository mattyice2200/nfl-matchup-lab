# Builds the NFL Matchup Lab data files from free nflverse data. Python standard library only.
import csv,gzip,io,json,math,os,subprocess,sys
from collections import defaultdict as dd
from datetime import datetime
B='https://github.com/nflverse/nflverse-data/releases/download/'
NICK=dict(p.split(':') for p in 'ARI:Cardinals,ATL:Falcons,BAL:Ravens,BUF:Bills,CAR:Panthers,CHI:Bears,CIN:Bengals,CLE:Browns,DAL:Cowboys,DEN:Broncos,DET:Lions,GB:Packers,HOU:Texans,IND:Colts,JAX:Jaguars,KC:Chiefs,LA:Rams,LAC:Chargers,LV:Raiders,MIA:Dolphins,MIN:Vikings,NE:Patriots,NO:Saints,NYG:Giants,NYJ:Jets,PHI:Eagles,PIT:Steelers,SEA:Seahawks,SF:49ers,TB:Buccaneers,TEN:Titans,WAS:Commanders'.split(','))
def get(p,need=True):
    r=subprocess.run(['curl','-fsSL','--retry','5','--retry-delay','10','--retry-all-errors','-m','120',p if p[:4]=='http' else B+p],capture_output=True)
    if r.returncode:
        if need: sys.exit('download failed: '+p)
        return []
    return list(csv.DictReader(io.StringIO(r.stdout.decode('utf-8'))))
def getgz(p):
    r=subprocess.run(['curl','-fsSL','--retry','5','--retry-delay','10','--retry-all-errors','-m','200',B+p],capture_output=True)
    if r.returncode: sys.exit('download failed: '+p)
    return csv.reader(io.TextIOWrapper(gzip.GzipFile(fileobj=io.BytesIO(r.stdout)),encoding='utf-8'))
f=lambda x:float(x) if x not in('','NA',None) else 0.0
# id: (label, function of summed totals t, higher is better for the offense, decimals)
M={'pts':('Points per game',lambda t:t['pts']/t['g'],1,1),
'yds':('Total yards per game',lambda t:(t['ry']+t['py'])/t['g'],1,1),
'rush_yds':('Rushing yards per game',lambda t:t['ry']/t['g'],1,1),
'ypc':('Yards per carry',lambda t:t['ry']/max(t['car'],1),1,2),
'rush_epa':('Rushing EPA per carry',lambda t:t['re']/max(t['car'],1),1,3),
'rush_td':('Rushing TDs per game',lambda t:t['rtd']/t['g'],1,2),
'pass_yds':('Net passing yards per game',lambda t:t['py']/t['g'],1,1),
'ypa':('Net yards per dropback',lambda t:t['py']/max(t['db'],1),1,2),
'pass_epa':('Passing EPA per dropback',lambda t:t['pe']/max(t['db'],1),1,3),
'pass_td':('Passing TDs per game',lambda t:t['ptd']/t['g'],1,2),
'pass_gross':('Passing yards per game',lambda t:t['pg']/t['g'],1,1),
'qb_rush':('QB rushing yards per game',lambda t:t['qbr']/t['g'],1,1),
'rb_rush':('RB rushing yards per game',lambda t:t['rbr']/t['g'],1,1),
'rb_rec':('RB receiving yards per game',lambda t:t['rbc']/t['g'],1,1),
'te_rec':('TE receiving yards per game',lambda t:t['tec']/t['g'],1,1),
'wr_rec':('WR receiving yards per game',lambda t:t['wrc']/t['g'],1,1),
'td_pass':('Passing TDs',lambda t:t['ptd']/t['g'],1,2),
**{'td_'+k:(k,lambda t,q=q:t[q+'_td']/t['g'],1,2) for k,q in(('qb_rush','qbr'),('rb_rush','rbr'),('rb_rec','rbc'),('te_rec','tec'),('wr_rec','wrc'))},
'sacks':('Sacks per game',lambda t:t['sk']/t['g'],0,2),
'to':('Turnovers per game',lambda t:t['to']/t['g'],0,2)}
# family: (stat, stat that should agree, who attacks)
FAM={'Rushing':('rush_yds','rush_epa','off'),'Passing':('pass_yds','pass_epa','off'),'Scoring':('pts','yds','off'),'Pass rush':('sacks','sacks','def'),'Takeaways':('to','to','def'),
 'QB rushing':('qb_rush','rush_epa','off'),'RB rushing':('rb_rush','rush_epa','off'),'RB receiving':('rb_rec','pass_epa','off'),'TE receiving':('te_rec','pass_epa','off'),'WR receiving':('wr_rec','pass_epa','off')}
RAW={'Rushing':'ry','Passing':'py','Scoring':'pts','Pass rush':'sk','Takeaways':'to','QB rushing':'qbr','RB rushing':'rbr','RB receiving':'rbc','TE receiving':'tec','WR receiving':'wrc'}
POS={'QB':('qbr',None),'RB':('rbr','rbc'),'TE':(None,'tec'),'WR':(None,'wrc')}
PL={}
G=get('schedules/games.csv',False) or get('https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv')
done=lambda g:g['home_score'] not in('','NA')
SEASON=max(int(g['season']) for g in G if done(g))
def load(season):
    pts={}
    for g in G:
        if int(g['season'])==season and done(g):
            pts[g['game_id'],g['home_team']]=f(g['home_score']);pts[g['game_id'],g['away_team']]=f(g['away_score'])
    PL[season]=get(f'stats_player/stats_player_week_{season}.csv');pp=dd(lambda:dd(float))
    for r in PL[season]:
        for k,c in zip(POS.get(r['position'],()),('rushing_yards','receiving_yards')):
            if k: pp[r['game_id'],r['team']][k]+=f(r[c]);pp[r['game_id'],r['team']][k+'_td']+=f(r[c.replace('yards','tds')])
    out=[]
    for r in get(f'stats_team/stats_team_week_{season}.csv'):
        if (r['game_id'],r['team']) not in pts: continue
        out.append(dict(w=int(r['week']),t=r['team'],o=r['opponent_team'],id=r['game_id'],g=1,pts=pts[r['game_id'],r['team']],
          ry=f(r['rushing_yards']),car=f(r['carries']),re=f(r['rushing_epa']),rtd=f(r['rushing_tds']),
          py=f(r['passing_yards'])-abs(f(r['sack_yards_lost'])),db=f(r['attempts'])+f(r['sacks_suffered']),pe=f(r['passing_epa']),ptd=f(r['passing_tds']),
          sk=f(r['sacks_suffered']),to=f(r['passing_interceptions'])+f(r['fumbles_lost_total']),pg=f(r['passing_yards']),**{k:pp[r['game_id'],r['team']][k] for k in KP}))
    return sorted(out,key=lambda r:r['w'])
KP=[k+z for z in('','_td') for k in('qbr','rbr','rbc','tec','wrc')]
KEYS='g pts ry car re rtd py db pe ptd sk to pg'.split()+KP
def table(rows,last=0):
    """{(team, side, stat): (value, rank)}; rank 1 is best for that side."""
    res={}
    for side,k in(('off','t'),('def','o')):
        by=dd(list)
        for r in rows: by[r[k]].append(r)
        tot={t:{x:sum(r[x] for r in rs[-last:]) for x in KEYS} for t,rs in by.items()}
        for m,(_,fn,hi,_d) in M.items():
            v={t:fn(x) for t,x in tot.items()}
            desc=bool(hi)==(side=='off')
            for t in v: res[t,side,m]=(v[t],1+sum((v[u]>v[t]) if desc else (v[u]<v[t]) for u in v))
    return res
def flags(T,off,de):
    """Matchup flags when `off` has the ball against `de`: attacker top 10 and at least 9 spots better."""
    for fam,(m,chk,who) in FAM.items():
        o,d=T.get((off,'off',m)),T.get((de,'def',m))
        if not o or not d: continue
        a,b=(o,d) if who=='off' else (d,o)
        gap=b[1]-a[1]
        if a[1]<=10 and gap>=9:
            c=(T[off,'off',chk][1],T[de,'def',chk][1])
            yield dict(fam=fam,stat=m,who=who,a=a,b=b,gap=gap,strong=gap>=20,agree=(c[1]-c[0] if who=='off' else c[0]-c[1])>=5)
num=lambda x:None if x in('','NA') else float(x)
def implied(g,team):
    s,t=num(g['spread_line']),num(g['total_line'])
    if s is None or t is None: return None
    return (t+s)/2 if team==g['home_team'] else (t-s)/2
cur=load(SEASON)
# ---- how past flags did ----
def backtest(season,rows):
    gm={g['game_id']:g for g in G if int(g['season'])==season};res=dd(lambda:[0,0])
    for w in sorted({r['w'] for r in rows if r['w']>=5}):
        T=table([r for r in rows if r['w']<w])
        for r in rows:
            if r['w']!=w or (r['t'],'off','pts') not in T: continue
            fl={x['fam']:x for x in flags(T,r['t'],r['o'])}  # compare flagged spots with other top-10 units, not everyone
            for fam,(m,_,who) in FAM.items():
                bar=implied(gm[r['id']],r['t']) if fam=='Scoring' else T[(r['t'],'off',m) if who=='off' else (r['o'],'def',m)][0]
                top=T[(r['t'],'off',m) if who=='off' else (r['o'],'def',m)][1]<=10
                if not top or bar is None or r[RAW[fam]]==bar: continue
                hit=r[RAW[fam]]>bar
                for tier in (['flag'] if fam in fl else ['other'])+(['strong'] if fam in fl and fl[fam]['strong'] else []):
                    res[fam,tier][0]+=1;res[fam,tier][1]+=hit
    return res
bt={SEASON:backtest(SEASON,cur)}
for y in range(SEASON-7,SEASON): bt[y]=backtest(y,load(y))
hist=[]
for label,ys in((f'{SEASON} so far',[SEASON]),(f'{SEASON-7} to {SEASON-1}',list(range(SEASON-7,SEASON)))):
    for fam in FAM:
        row=dict(key=f'{fam} {"now" if ys==[SEASON] else "past"}',period=label,scope='now' if ys==[SEASON] else 'past',fam=fam,test='beat the betting market’s implied team total' if fam=='Scoring' else 'beat that team’s own average')
        for tier in('other','flag','strong'):
            n=sum(bt[y][fam,tier][0] for y in ys);h=sum(bt[y][fam,tier][1] for y in ys)
            row[tier+'_n']=n;row[tier+'_pct']=round(100*h/n,1) if n else None
        hist.append(row)
# ---- current rankings ----
S,L=table(cur),table(cur,4);ranks=[]
for scope,T in(('season',S),('last4',L)):
    for (t,side,m),(v,rk) in sorted(T.items()):
        if m[:3]=='td_': continue
        ranks.append(dict(key=f'{t} {side} {m} {scope}',team=t,name=NICK.get(t,t),side=side,stat=m,label=M[m][0],scope=scope,value=round(v,M[m][3]),rank=rk))
# ---- upcoming games ----
sg=[g for g in G if int(g['season'])==SEASON];open_=[g for g in sg if not done(g)]
wks=sorted({int(g['week']) for g in open_})[:2]
WN={'WC':'Wild Card round','DIV':'Divisional round','CON':'Conference championships','SB':'Super Bowl'}
pl=PL[SEASON];inj={(r['week'],r['team'],r['full_name']):r['report_status'] for r in get(f'injuries/injuries_{SEASON}.csv',False)}
def lead(team,col,wk,pos=()):
    ws=sorted({r['w'] for r in cur if r['t']==team})[-3:];c=dd(float);late=set()
    for r in pl:
        if r['team']==team and int(r['week']) in ws and (not pos or r['position'] in pos):
            c[r['player_display_name']]+=f(r[col])
            if int(r['week']) in ws[-2:]: late.add(r['player_display_name'])
    for n in sorted(c,key=lambda n:-c[n]):
        st=inj.get((str(wk),team,n),'')
        if n in late and st not in('Out','Doubtful') and c[n]>0: return n+(' (questionable)' if st=='Questionable' else '')
    return ''
NOUN={'Rushing':('rushing offense','run defense','rushing yards a game'),'Passing':('passing offense','pass defense','net passing yards a game'),'Scoring':('scoring offense','scoring defense','points a game'),'Pass rush':('pass rush','pass protection','sacks a game'),'Takeaways':('takeaway defense','ball security','takeaways a game'),
 **{p+' '+k:(p+' '+k,'defense against '+p+(' runs' if k=='rushing' else ' catches'),p+' '+k+' yards a game') for p,k in(('QB','rushing'),('RB','rushing'),('RB','receiving'),('TE','receiving'),('WR','receiving'))}}
poss=lambda n:n+('’' if n.endswith('s') else '’s')
games,fl=[],[]
for g in open_:
    wk=int(g['week'])
    if wk not in wks: continue
    h,a=g['home_team'],g['away_team'];mine=[]
    for off,de in((a,h),(h,a)):
        for x in flags(S,off,de):
            att,dfn=(off,de) if x['who']=='off' else (de,off);fam=x['fam'];n=NOUN[fam];m=x['stat'];d=M[m][3]
            qb=g['away_qb_name'] if off==a else g['home_qb_name'];it=implied(g,off)
            look={'Rushing':' and '.join(y for y in(lead(off,'carries',wk)+' rushing yards' if lead(off,'carries',wk) else '',NICK[off]+' team rushing yards') if y),
              'Passing':' and '.join(y for y in((qb+' passing yards') if qb else NICK[off]+' QB passing yards',(lead(off,'targets',wk)+' receiving yards') if lead(off,'targets',wk) else '') if y),
              'Scoring':f'{NICK[off]} team total over'+(f' (market implies {it:.1f})' if it else ''),
              'Pass rush':f'{NICK[att]} sacks over','Takeaways':(qb or NICK[off]+' QB')+' to throw an interception',
              'QB rushing':(qb or NICK[off]+' QB')+' rushing yards','RB rushing':(lead(off,'carries',wk,('RB',)) or NICK[off]+' RB')+' rushing yards',
              **{p+' receiving':(lead(off,'targets',wk,(p,)) or NICK[off]+' '+p)+' receiving yards' for p in('RB','TE','WR')}}[fam]
            s1,s2=('off','def') if x['who']=='off' else ('def','off')
            r=dict(id=f"{g['game_id']} {off} {fam}",game=g['game_id'],week=wk,fam=fam,strength='Strong' if x['strong'] else 'Good',att=att,dfn=dfn,att_name=NICK[att],dfn_name=NICK[dfn],opp=f'{a} at {h}',
              att_rank=x['a'][1],dfn_rank=x['b'][1],gap=x['gap'],att_val=round(x['a'][0],d),dfn_val=round(x['b'][0],d),att_l4=L[att,s1,m][1],dfn_l4=L[dfn,s2,m][1],
              holds='yes' if L[dfn,s2,m][1]-L[att,s1,m][1]>=9 else 'no',agree='yes' if x['agree'] else 'no',att_noun=n[0],dfn_noun=n[1],unit=n[2],look=look)
            r['score']=x['gap']+(4 if r['agree']=='yes' else 0)+(4 if r['holds']=='yes' else 0)
            r['text']=f"{poss(NICK[att])} {n[0]} (#{x['a'][1]}, {x['a'][0]:.1f} {n[2]}) meets {poss(NICK[dfn])} {n[1]} (#{x['b'][1]}, {x['b'][0]:.1f}{' giveaways' if fam=='Takeaways' else ' allowed'})."
            mine.append(r)
    mine.sort(key=lambda r:-r['score']);fl+=mine
    seen=set()  # Rushing and RB rushing (or Passing and WR receiving) for one team tell the same story: keep the better
    for r in mine:
        k=(r['att'],{'RB rushing':'Rushing','WR receiving':'Passing'}.get(r['fam'],r['fam']));r['repeat']='yes' if k in seen else 'no';seen.add(k)
    mine=[r for r in mine if r['repeat']=='no']
    txt=[]
    if mine:
        txt+=[r['text'] for r in mine[:2]]
        cold=[r for r in mine[:2] if r['holds']=='no']
        if cold: txt.append('Caution: over the last four games '+' and '.join(f"{poss(r['att_name'])} {r['fam'] if r['fam'][:3] in('QB ','RB ','TE ','WR ') else r['fam'].lower()} matchup looks much closer (#{r['att_l4']} vs #{r['dfn_l4']})" for r in cold)+'.')
    else: txt.append('No category here pairs a top-10 unit with an opponent at least nine spots worse. Nothing stands out.')
    sp,tt=num(g['spread_line']),num(g['total_line']);dt=datetime.strptime(g['gameday']+' '+(g['gametime'] or '13:00'),'%Y-%m-%d %H:%M')
    line='No line yet' if sp is None else 'Pick’em' if sp==0 else f"{h if sp>0 else a} -{abs(sp):g}"
    games.append(dict(id=g['game_id'],week=wk,sort=g['gameday']+g['gametime'],week_name=WN.get(g['game_type'],f'Week {wk}'),away=a,home=h,away_name=NICK[a],home_name=NICK[h],kick=dt.strftime('%a %b %-d, %-I:%M %p ET'),line=line,total=tt,away_implied=implied(g,a) and round(implied(g,a),1),home_implied=implied(g,h) and round(implied(g,h),1),n_flags=len(mine),n_strong=sum(r['strength']=='Strong' for r in mine),summary=' '.join(txt),look='; '.join(r['look'] for r in mine[:2])))
games.sort(key=lambda g:g['sort']);fl.sort(key=lambda r:(r['week'],-r['score']))
# ---- the grid: every team, its opponent and both sides' ranks ----
GRID=('pass_gross','qb_rush','rb_rush','rb_rec','te_rec','wr_rec','td_pass','td_qb_rush','td_rb_rush','td_rb_rec','td_te_rec','td_wr_rec');slate=[]
for g in sg:
    if int(g['week']) not in wks: continue
    for t,o in((g['away_team'],g['home_team']),(g['home_team'],g['away_team'])):
        for scope,T in(('season',S),('last4',L)):
            slate.append(dict(key=f"{g['week']} {t} {scope}",week=int(g['week']),week_name=WN.get(g['game_type'],f"Week {g['week']}"),scope=scope,team=t,name=NICK[t],opp=o,opp_name=NICK[o],played='yes' if done(g) else 'no',
              **{'t_'+m:T[t,'off',m][1] for m in GRID},**{'o_'+m:T[o,'def',m][1] for m in GRID}))
# ---- touchdowns: chances by field position, turned into a scoring estimate per player ----
def chances(season):
    """Every carry and target as (game, team, player, kind of chance, touchdown?)."""
    R=getgz(f'pbp/play_by_play_{season}.csv.gz');H=next(R);ix={n:H.index(n) for n in('game_id','posteam','play_type','two_point_attempt','yardline_100','air_yards','rusher_player_id','receiver_player_id','rush_touchdown','pass_touchdown','td_player_id')};out=[]
    for x in R:
        q=lambda n:x[ix[n]]
        if q('play_type') not in('run','pass') or f(q('two_point_attempt')) or q('yardline_100') in('','NA'): continue
        y=int(f(q('yardline_100')));run=q('play_type')=='run';p=q('rusher_player_id') if run else q('receiver_player_id')
        if p in('','NA'): continue
        if run: k='r'+('1' if y<=1 else '2' if y<=2 else '5' if y<=5 else '10' if y<=10 else '20' if y<=20 else '99')
        else: k='p'+('e' if q('air_yards') not in('','NA') and f(q('air_yards'))>=y else 'n')+('5' if y<=5 else '10' if y<=10 else '20' if y<=20 else '99')
        out.append((q('game_id'),q('posteam'),p,k,int((f(q('rush_touchdown')) if run else f(q('pass_touchdown')))==1 and q('td_player_id')==p),y))
    return out
CH={y:chances(y) for y in(SEASON-2,SEASON-1,SEASON)}
def rates(ys):
    n=dd(lambda:[0,0])
    for y in ys:
        for c in CH[y]: n[c[3]][0]+=1;n[c[3]][1]+=c[4]
    return {k:t/m for k,(m,t) in n.items()}
SKILL=('QB','RB','WR','TE')
def pgames(season,rate):
    """One row per skill player per game: expected TDs from his chances, actual TDs, chances inside the 10."""
    a=dd(lambda:[0.,0,0,0])
    for g,t,p,k,td,y in CH[season]:
        z=a[g,p];z[0]+=rate.get(k,0);z[1]+=td;z[2]+=y<=10;z[3]+=k[:2]=='pe'
    return sorted((dict(w=int(r['week']),id=r['player_id'],n=r['player_display_name'],pos=r['position'],t=r['team'],o=r['opponent_team'],g=r['game_id'],x=a[r['game_id'],r['player_id']][0],td=a[r['game_id'],r['player_id']][1],i10=a[r['game_id'],r['player_id']][2],ez=a[r['game_id'],r['player_id']][3]) for r in PL[season] if r['position'] in SKILL and f(r['carries'])+f(r['targets'])>0),key=lambda r:r['w'])
def tdmodel(P,it,avg):
    """estimate(player rows so far, opponent, implied points) from games in P."""
    al=dd(float);ng=dd(set);lg=dd(float)
    for r in P: al[r['o'],r['pos']]+=r['x'];lg[r['pos']]+=r['x'];ng[r['o']].add(r['g'])
    N=sum(len(v) for v in ng.values()) or 1
    def est(h,o,imp):
        pos=h[-1]['pos'];pr={'RB':.25,'WR':.15,'TE':.13,'QB':.1}[pos];l5=h[-5:]
        base=.5*(sum(r['x'] for r in h)+3*pr)/(len(h)+3)+.5*(sum(r['x'] for r in l5)+2*pr)/(len(l5)+2)
        m=lg[pos]/N;d=(al[o,pos]+6*m)/(len(ng[o])+6)/m if m else 1
        return 1-math.exp(-base*d*((imp/avg)**.8 if imp else 1)),d
    return est
def tdtest(season,rate):
    P=pgames(season,rate);gm={g['game_id']:g for g in G};out=[]
    for w in range(5,max(r['w'] for r in P)+1):
        past=[r for r in P if r['w']<w];H=dd(list)
        for r in past: H[r['id']].append(r)
        est=tdmodel(past,None,22.5)
        for r in P:
            if r['w']==w and r['id'] in H: out.append((est(H[r['id']],r['o'],implied(gm[r['g']],r['t']))[0],r['td']>0,r['g'],r['pos']))
    return out
P=pgames(SEASON,rates(CH));H=dd(list);tdp=[];tdh=[]
for r in P: H[r['id']].append(r)
est=tdmodel(P,None,22.5);last={t:sorted({r['w'] for r in cur if r['t']==t})[-4:] for t in NICK}
def odds(p):
    o=100*(1-p)/p if p<=.5 else -100*p/(1-p);o=5*round(o/5);return f'+{o}' if o>0 else str(o)
for g in open_:
    if int(g['week']) not in wks: continue
    for t,o,qb in((g['away_team'],g['home_team'],g['away_qb_name']),(g['home_team'],g['away_team'],g['home_qb_name'])):
        for i,h in H.items():
            z=h[-1];st=inj.get((g['week'],t,z['n']),'')
            if z['t']!=t or z['w'] not in last[t][-2:] or st in('Out','Doubtful') or (z['pos']=='QB' and qb and z['n']!=qb): continue
            p,d=est(h,o,implied(g,t))
            if p<.12: continue
            l4=[r for r in h if r['w'] in last[t]]
            tdp.append(dict(key=f"{g['week']} {i}",week=int(g['week']),week_name=WN.get(g['game_type'],f"Week {g['week']}"),player=z['n'],pos=z['pos'],team=t,opp=o,opp_name=NICK[o],chance=round(100*p),fair=odds(round(p,2)),tds=sum(r['td'] for r in h),games=len(h),near=sum(r['i10'] for r in l4),ez=sum(r['ez'] for r in l4),expected=round(sum(r['x'] for r in h),1),matchup='easier' if d>=1.12 else 'tougher' if d<=.88 else 'average',status='Questionable' if st=='Questionable' else '',kick=g['gameday']+g['gametime']))
tdp.sort(key=lambda r:(r['week'],-r['chance'],-r['expected']))
def longshots(c):
    """From players outside the top two with a 12-28% chance: those with goal-line work, touchdowns owed, or an easier matchup."""
    c=[r for r in c if 12<=r['chance']<=28 and (r['near']+r['ez']>=3 or r['expected']-r['tds']>=1)]
    return sorted(c,key=lambda r:-(r['near']+r['ez']+2*(r['expected']-r['tds'])+(2 if r['matchup']=='easier' else -2 if r['matchup']=='tougher' else 0)))[:2]
for r in tdp: r.update(pick='',why='',game='')
s_=lambda n,w:f"{n} {w}{'' if n==1 else 's'}"
for g in open_:
    c=[r for r in tdp if r['week']==int(g['week']) and r['team'] in(g['home_team'],g['away_team'])]
    for r in c: r['game']=g['game_id']
    for kind,rs in(('top',c[:2]),('long',longshots(c[2:]))):
        for r in rs:
            b=[];u=[s_(r['near'],'look')+' inside the 10'] if r['near'] else []
            if r['ez']>=2: u.append(s_(r['ez'],'end-zone target'))
            if u: b.append(' and '.join(u)+' in the last 4 games')
            if r['expected']-r['tds']>=1: b.append(f"{'No' if r['tds']==0 else r['tds']} TD{'' if r['tds']==1 else 's'} on chances usually worth about {round(r['expected'])}")
            if r['matchup']!='average': b.append(r['matchup'].capitalize()+' matchup')
            t='. '.join(b)+'.' if b else f"{s_(r['tds'],'TD')} in {r['games']} games.";r.update(pick=kind,why=t)
# test each season with chance values learned only from earlier seasons
for y,tr in((SEASON-1,[SEASON-2]),(SEASON,[SEASON-2,SEASON-1])):
    T=tdtest(y,rates(tr))
    for lo,hi,lab in((.1,.2,'10–20%'),(.2,.3,'20–30%'),(.3,.4,'30–40%'),(.4,.5,'40–50%'),(.5,1.01,'Over 50%')):
        b=[x for x in T if lo<=x[0]<hi]
        if b: tdh.append(dict(key=f'{y} {lab}',season=str(y)+(' so far' if y==SEASON else ''),band=lab,n=len(b),said=round(100*sum(x[0] for x in b)/len(b),1),scored=round(100*sum(x[1] for x in b)/len(b),1)))
# ---- early stats: games that are final but not in nflverse's finished files yet ----
import quick
R=get(f'weekly_rosters/roster_weekly_{SEASON}.csv',False);final={r['id'] for r in cur};early={};late=[];ids={};person={}
for r in R:
    if r.get('smart_id') and r['gsis_id']: ids[r['smart_id'].lower()]=r['gsis_id'];person[r['gsis_id']]=(r['full_name'],r['position'])
for r in pl: person[r['player_id']]=(r['player_display_name'],r['position'])
for g in sg:
    if not done(g) or g['game_id'] in final: continue
    try:
        blob=quick.fetch(g['game_id'])
        if not blob: continue
        PQ,TQ,score=quick.tally(blob,g['home_team'],g['away_team'],ids)
        if (score[g['home_team']],score[g['away_team']])!=(int(f(g['home_score'])),int(f(g['away_score']))): raise ValueError('score does not match the schedule')
    except Exception as e:
        print('early stats skipped for',g['game_id'],repr(e));continue
    row=lambda t,x:defaultdict_row(x,week=g['week'],team=t,opponent_team=g['away_team'] if t==g['home_team'] else g['home_team'],game_id=g['game_id'])
    def defaultdict_row(x,**k): return dd(int,{**x,**k})
    late+=[row(t,{**x,'player_id':i,'player_display_name':person[i][0],'position':person[i][1]}) for (t,i),x in PQ.items() if i in person]
    early[g['game_id']]=(TQ,score)
# ---- players: every game this season for the search page ----
LOG=('attempts','passing_yards','passing_tds','passing_interceptions','carries','rushing_yards','rushing_tds','targets','receptions','receiving_yards','receiving_tds')
byp=dd(list)
for r in pl+late:
    if r['position'] in SKILL and f(r['attempts'])+f(r['carries'])+f(r['targets'])>0: byp[r['player_id']].append(r)
players=[]
for i,rs in byp.items():
    rs.sort(key=lambda r:int(r['week']));z=rs[-1]
    players.append(dict(left=sum(g['game_type']=='REG' and g['game_id'] not in final and g['game_id'] not in early and z['team'] in(g['home_team'],g['away_team']) for g in sg),id=i,name=z['player_display_name'],pos=z['position'],team=z['team'],status=inj.get((str(wks[0]),z['team'],z['player_display_name']),'') if wks else '',
      log=[[int(r['week']),r['opponent_team']]+[int(f(r[c])) for c in LOG] for r in rs]))
players.sort(key=lambda p:-sum(g[3]*.4+g[7]+g[11] for g in p['log']))
# ---- injuries: who is out, and who picked up the work in games he missed ----
snaps={(int(r['week']),r['team'],r['player']):f(r['offense_snaps']) for r in get(f'snap_counts/snap_counts_{SEASON}.csv',False)}
rw=dd(int)
for r in R: rw[r['team']]=max(rw[r['team']],int(r['week']))
ros={(r['team'],r['gsis_id']):r['status'] for r in R if int(r['week'])==rw[r['team']]}
use=dd(dict)  # (team, player id) -> week -> (pass attempts, carries, targets)
who={}
for r in pl:
    if r['position'] in SKILL: use[r['team'],r['player_id']][int(r['week'])]=(f(r['attempts']),f(r['carries']),f(r['targets']));who[r['player_id']]=(r['player_display_name'],r['position'],r['team'])
tw=dd(set)
for r in cur: tw[r['t']].add(r['w'])
reported={(r[0],r[1]) for r in inj};injuries=[]
mean=lambda v:sum(v)/len(v) if v else 0
for t in NICK:
    g=next((g for g in sorted(open_,key=lambda g:(int(g['week']),g['gameday'])) if t in(g['home_team'],g['away_team'])),None)
    if not g or int(g['week']) not in wks: continue
    def status(i):
        if ros.get((t,i))=='RES': return 'Injured reserve'
        s=inj.get((g['week'],t,who[i][0]),'')
        if s: return s
        if (g['week'],t) not in reported and max(tw[t]) not in use[t,i] and ros.get((t,i))=='INA': return 'Missed last game'
        return ''
    mates=[i for (tt,i) in use if tt==t and who[i][2]==t]
    st={i:status(i) for i in mates}
    for i in mates:
        n,pos,_=who[i];u=use[t,i];missed=[w for w in sorted(tw[t]) if w not in u and w>min(u)]
        big=mean([a for a,_,_ in u.values()])>=15 if pos=='QB' else mean([c+x for _,c,x in u.values()])>=4.5
        gone=len([w for w in tw[t] if w>max(u)])
        if not st[i] or not big or gone>4 or len(u)<min(3,len(tw[t])/2): continue  # regulars only; long absences are already in the averages
        gain=[]
        for j in mates:
            if j==i or st[j] in('Out','Doubtful','Injured reserve','Missed last game'): continue
            if who[j][1] not in {'QB':('QB',),'RB':('RB',),'WR':('WR','TE'),'TE':('TE','WR')}[pos]: continue
            v=use[t,j];k=(lambda z:z[0]) if pos=='QB' else (lambda z:z[1]+z[2])
            a=[k(v[w]) for w in v if w in u];b=[k(v[w]) for w in v if w in missed]
            if b and mean(b)-mean(a)>=1.5 and mean(b)>=3: gain.append(dict(name=who[j][0],pos=who[j][1],team=t,before=round(mean(a),1),after=round(mean(b),1),n=len(b)))
        gain.sort(key=lambda r:r['before']-r['after'])
        nxt=[who[j][0] for j in sorted((j for j in mates if j!=i and who[j][1]==pos and st[j] not in('Out','Doubtful','Injured reserve','Missed last game') and max(use[t,j])>=max(tw[t])-2),key=lambda j:-mean([sum(z) for w,z in use[t,j].items() if w>max(tw[t])-4]))][:2]
        injuries.append(dict(key=f"{g['week']} {i}",week=int(g['week']),game=g['game_id'],name=n,pos=pos,team=t,opp=g['home_team'] if t==g['away_team'] else g['away_team'],status=st[i],attempts=round(mean([a for a,_,_ in u.values()]),1),carries=round(mean([c for _,c,_ in u.values()]),1),targets=round(mean([x for _,_,x in u.values()]),1),missed=len(missed),gain=gain[:3],next=nxt))
rank_={'Out':0,'Injured reserve':0,'Doubtful':1,'Missed last game':2,'Questionable':3}
injuries.sort(key=lambda r:(rank_.get(r['status'],4),-(r['attempts']+r['carries']+r['targets'])))
venue={g['game_id']:g for g in sg}
for r in games: r.update(outdoor='yes' if venue[r['id']]['roof']=='outdoors' else 'no',sid=venue[r['id']]['stadium_id'])
# ---- parlay legs: chances that players reach common lines, plus touchdowns and winners ----
import props
train=dd(list);info_={g['game_id']:g for g in G}
wind_={r['id']:r['w'] for r in json.load(open(os.environ['WEATHER']))} if os.path.exists(os.environ.get('WEATHER','')) else {}
for y in range(SEASON-6,SEASON+1):
    for s,v in props.walk(props.games(PL[y]),info_).items(): train[s]+=v
chance_=props.Chance(train);pg=props.games(pl);fc=props.Forecast().add(pg);ph=dd(list);legs=[]
for r in pg: ph[r['id']].append(r)
for g in open_:
    if int(g['week']) not in wks: continue
    b=dict(game=g['game_id'],week=int(g['week']))
    for t,o,qb in((g['away_team'],g['home_team'],g['away_qb_name']),(g['home_team'],g['away_team'],g['home_qb_name'])):
        at=props.setting(g,t,wind_.get(g['game_id'],0))
        for i,h in ph.items() if at else ():
            n,pos,tm=who[i];st=inj.get((g['week'],t,n),'')
            if tm!=t or len(h)<3 or h[-1]['w'] not in last[t][-2:] or st in('Out','Doubtful') or ros.get((t,i))=='RES' or (pos=='QB' and qb and n!=qb): continue
            for s,(_,ps,least,lines) in props.STATS.items():
                if pos not in ps: continue
                m0,m=fc.mean(h,o,s,at,int(g['week']))
                if m0<least: continue
                for L in lines:
                    p=chance_(s,pos,m,L)
                    if .28<=p<=.9: legs.append(dict(b,player=n,pos=pos,team=t,opp=o,s=s,line=L,p=round(100*p,1),q=int(st=='Questionable')))
    ho,ao=num(g['home_moneyline']),num(g['away_moneyline'])
    if ho and ao:
        im=lambda x:100/(100+x) if x>0 else -x/(100-x)
        for t,o,x,z in((g['home_team'],g['away_team'],ho,ao),(g['away_team'],g['home_team'],ao,ho)):
            p=im(x)/(im(x)+im(z))
            if .28<=p<=.9: legs.append(dict(b,player='',pos='',team=t,opp=o,s='win',line=0,p=round(100*p,1),q=0,odds=int(x)))
for r in tdp:
    if r['chance']>=28: legs.append(dict(game=r['game'],week=r['week'],player=r['player'],pos=r['pos'],team=r['team'],opp=r['opp'],s='td',line=1,p=r['chance'],q=int(r['status']=='Questionable')))
# facts used to grade earlier picks (not published)
actuals=dict(team={f"{r['id']} {r['t']}":{k:r[k] for k in('pts','ry','py','sk','to','qbr','rbr','rbc','tec','wrc')} for r in cur},
  td={f"{r['game_id']} {r['player_id']}":f(r['rushing_tds'])+f(r['receiving_tds']) for r in pl},
  snaps=[f"{w} {t} {n}" for (w,t,n),s in snaps.items() if s>0],snap_weeks=sorted({f"{w} {t}" for (w,t,n) in snaps}))
for gid,(TQ,score) in early.items():
    for t,x in TQ.items():
        by={k:sum(r[c] for r in late if r['game_id']==gid and r['team']==t and r['position']==p) for k,p,c in(('qbr','QB','rushing_yards'),('rbr','RB','rushing_yards'),('rbc','RB','receiving_yards'),('tec','TE','receiving_yards'),('wrc','WR','receiving_yards'))}
        actuals['team'][f'{gid} {t}']=dict(pts=score[t],ry=x['rushing_yards'],py=x['passing_yards']-abs(x['sack_yards_lost']),sk=x['sacks_suffered'],to=x['passing_interceptions']+x['fumbles_lost_total'],**by)
for r in late: actuals['td'][f"{r['game_id']} {r['player_id']}"]=r['rushing_tds']+r['receiving_tds']
actuals['early']=sorted(early)
counted={r['id'] for r in cur}  # final scores can post hours before the stats do
lastg=max((g for g in sg if g['game_id'] in counted),key=lambda g:g['gameday'])
info=[dict(season=SEASON,week=wks[0] if wks else None,through=datetime.strptime(lastg['gameday'],'%Y-%m-%d').strftime('%b %-d, %Y'),through_week=int(lastg['week']),counted=len(counted),waiting=sum(done(g) and g['game_id'] not in counted and g['game_id'] not in early for g in sg),early=sorted(early),games=len(games))]
os.makedirs('out',exist_ok=True)
me=open(os.path.abspath(__file__)).read()
for n,rows in(('ranks',ranks),('games',games),('flags',fl),('history',hist),('slate',slate),('td_players',tdp),('td_check',tdh),('players',players),('injuries',injuries),('legs',legs),('_actuals',actuals),('info',info)):
    meta=[dict(label='Source',value='nflverse public data (github.com/nflverse)')]+([dict(label='build.py',value=me,type='code',lang='python')] if n=='info' else [])
    json.dump(dict(rows=rows,meta=meta),open(f'out/{n}.json','w'),ensure_ascii=False,allow_nan=False)
assert len(ranks)==32*18*2*2,len(ranks)
print(json.dumps(info),len(games),'games',len(fl),'flags')
