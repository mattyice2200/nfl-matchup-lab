{
const $$=(s)=>[...document.querySelectorAll('.ml '+s)];
const el=(tag,cls,...kids)=>{const e=document.createElement(tag);if(cls)e.className=cls;e.append(...kids.filter(k=>k!=null));return e};
const mark=(src,where,field,val)=>{const s=el('span','',String(val));s.dataset.source=src;s.dataset.where=where;s.dataset.field=field;return s};
const S={wk:null,fam:'',all:false,scope:'season',a:null,b:null,side:'off',sort:'pts',per:'past',gw:null,gt:'',gs:'name',ts:'t_td_rb_rush',tw:null,tp:'',tall:false};
const C=()=>dash.colors;
const ready=(e,...ids)=>{const g=ids.map(i=>dash.data(i));if(g.some(x=>x.status==='loading'))return null;e.classList.remove('dash-skeleton');
  if(g.some(x=>x.status!=='ok')){e.replaceChildren(el('p','ml-m','This part could not load its data. Reload to try again.'));return null}return g.map(x=>x.data)};
const redraw=(...n)=>n.forEach(x=>dash.draw(x));
const tabs=['grid','matchups','touchdowns','parlay','players','incentives','injuries','experts','compare','rankings','results'];
const show=(id,link=true)=>{$$('.ml-sec').forEach(s=>s.hidden=s.id!==id);$$('.ml-tab').forEach(t=>{const on=t.dataset.tab===id;t.setAttribute('aria-selected',on);t.tabIndex=on?0:-1});const at=$$('.ml-tab[aria-selected=true]')[0];if(at){const b=at.parentElement;b.scrollLeft=at.offsetLeft-(b.clientWidth-at.offsetWidth)/2}if(link)dash.setLink(id)};
$$('.ml-tab').forEach((t,i,all)=>{t.addEventListener('click',()=>show(t.dataset.tab));t.addEventListener('keydown',e=>{const d={ArrowRight:1,ArrowLeft:-1}[e.key];if(d){const n=all[(i+d+all.length)%all.length];n.focus();show(n.dataset.tab)}})});
if(tabs.includes(location.hash.slice(1)))show(location.hash.slice(1),false);
addEventListener('beforeprint',()=>$$('.ml-sec').forEach(s=>s.hidden=false));
addEventListener('afterprint',()=>show(($$('.ml-tab[aria-selected=true]')[0]||{dataset:{tab:'grid'}}).dataset.tab,false));
$$('#fam').forEach(s=>s.addEventListener('change',()=>{S.fam=s.value;S.all=false;redraw('picks','more')}));
$$('#side').forEach(s=>s.addEventListener('change',()=>{S.side=s.value;redraw('table')}));
$$('#per').forEach(s=>s.addEventListener('change',()=>{S.per=s.value;redraw('hist')}));
$$('[data-scope]').forEach(s=>s.addEventListener('change',()=>{S.scope=s.value;$$('[data-scope]').forEach(o=>o.value=s.value);redraw('grid','tdgrid','cmp','table')}));

dash.draw('headline',e=>{const f=dash.data('flags'),i=dash.data('info');if(f.status!=='ok'||i.status!=='ok'||!i.data[0]){e.textContent='—';return}
  const n=i.data[0],t=f.data.filter(r=>r.week===n.week),b=t[0];
  if(n.week==null){e.textContent='The season is over. Matchups return when the next schedule has games to play.';return}
  e.textContent=(b?`Top matchup left in week ${n.week}: ${b.text} `:`No matchup clears the bar in week ${n.week}. `)+`Rankings include games through ${n.through}${n.waiting?`, with ${n.waiting} finished game${n.waiting===1?'':'s'} still waiting on stats`:''}.${n.early?.length?` Results and player pages also have early stats from ${n.early.length} game${n.early.length===1?'':'s'} that just ended.`:''}`});
dash.draw('wk',e=>{const g=dash.data('games');const w=g.status==='ok'?[...new Map(g.data.map(r=>[r.week,r.week_name]))]:[];if(S.wk==null&&w.length)S.wk=w[0][0];
  e.replaceChildren(...w.map(([k,n])=>new Option(n,k)));e.value=S.wk;e.onchange=()=>{S.wk=+e.value;S.all=false;redraw('picks','more','games')}});
const wkOf=()=>S.wk??dash.data('games').data[0]?.week;
const chosen=()=>dash.data('flags').data.filter(r=>r.week===wkOf()&&(S.fam?r.fam===S.fam:r.repeat==='no'));
// 1 is best for the offense: green, through yellow, to red
const heat=g=>{const a=[72,160,100],b=[232,187,64],c=[203,69,64],t=(g-1)/31,[p,q,k]=t<.5?[a,b,t*2]:[b,c,t*2-1];return `rgb(${p.map((v,i)=>Math.round(v+(q[i]-v)*k))})`};
const weeksOf=d=>[...new Map(d.map(r=>[r.week,r.week_name]))];
dash.draw('gw',e=>{const g=dash.data('slate'),w=g.status==='ok'?weeksOf(g.data).sort((a,b)=>a[0]-b[0]):[];if(S.gw==null&&w.length)S.gw=w[0][0];
  e.replaceChildren(...w.map(([k,n])=>new Option(n,k)));e.value=S.gw;e.onchange=()=>{S.gw=+e.value;S.gt='';redraw('gt','grid')}});
const slateRows=wk=>{const d=dash.data('slate').data,w=wk??S.gw??Math.min(...d.map(r=>r.week));return d.filter(r=>r.week===w&&r.scope===S.scope)};
dash.draw('gt',e=>{const ok=dash.data('slate').status==='ok',r=ok?slateRows().sort((a,b)=>a.name<b.name?-1:1):[];e.replaceChildren(new Option('All teams',''),...r.map(x=>new Option(x.name,x.team)));e.value=S.gt;e.onchange=()=>{S.gt=e.value;redraw('grid')}});
const GC=[['pass_gross','Passing'],['qb_rush','QB Rushing'],['rb_rush','RB Rushing'],['rb_rec','RB Receiving'],['te_rec','TE Receiving'],['wr_rec','WR Receiving']];
const GF=[...GC.map(([k,n])=>['t_'+k,n]),...GC.map(([k,n])=>['o_'+k,'vs '+n])];
const gridTable=(e,r,cols,sk,self)=>{
  const k=S[sk];r=r.slice().sort((a,b)=>k[1]!=='_'?(a[k]<b[k]?-1:1):k[0]==='t'?a[k]-b[k]:b[k]-a[k]);
  const th=(f,l,c)=>{const b=el('button','',l);b.type='button';b.setAttribute('aria-pressed',k===f);b.onclick=()=>{S[sk]=f;redraw(self)};const h=el('th',c||'',b);h.dataset.field=f;h.scope='col';return h};
  const row=x=>{const b=el('button','',x.name);b.type='button';b.setAttribute('aria-label',`Compare ${x.name} and ${x.opp_name}`);b.onclick=()=>{S.a=x.team;S.b=x.opp;show('compare');redraw('ta','tb','cmp')};
   const tr=el('tr','',el('td','n s',b),el('td','n',x.opp_name,x.played==='yes'?el('small','',' (final)'):null),...cols.map(([f],i)=>{const c=el('td',i===6?'o1':'',String(x[f])),g=i<6?x[f]:33-x[f];c.style.background=heat(g);return c}));tr.dataset.key=x.key;return tr};
  const t=el('table','ml-g',el('thead','',(()=>{const a=el('th','s'),b=el('th',''),c=el('th','grp','Team offense: what it gains'),d=el('th','grp o1','Opponent defense: what it allows');c.colSpan=d.colSpan=6;return el('tr','',a,b,c,d)})(),el('tr','',th('name','Team','s'),th('opp_name','Opponent'),...cols.map(([f,l],i)=>th(f,l,i===6?'o1':'')))),el('tbody','',...r.map(row)));t.dataset.source='slate';t.dataset.rowKey='key';
  const x=e.scrollLeft;e.replaceChildren(t);e.scrollLeft=x};
const noGames=e=>e.replaceChildren(el('p','ml-m','No games left on the schedule.'));
dash.draw('grid',e=>{if(!ready(e,'slate'))return;let r=slateRows();if(!r.length)return noGames(e);
  if(S.gt){const t=r.find(x=>x.team===S.gt);r=r.filter(x=>x===t||(t&&x.team===t.opp))}gridTable(e,r,GF,'gs','grid')});
const TC=[['pass','Passing TD'],['qb_rush','QB Rush TD'],['rb_rush','RB Rush TD'],['rb_rec','RB Rec TD'],['te_rec','TE Rec TD'],['wr_rec','WR Rec TD']];
const TF=[...TC.map(([k,n])=>['t_td_'+k,n]),...TC.map(([k,n])=>['o_td_'+k,'vs '+n])];
const tdWeek=()=>S.tw??dash.data('td_players').data[0]?.week;
dash.draw('tdgrid',e=>{if(!ready(e,'slate','td_players'))return;const r=slateRows(tdWeek());if(!r.length)return noGames(e);gridTable(e,r,TF,'ts','tdgrid')});
dash.draw('tw',e=>{const g=dash.data('td_players'),w=g.status==='ok'?weeksOf(g.data).sort((a,b)=>a[0]-b[0]):[];e.replaceChildren(...w.map(([k,n])=>new Option(n,k)));e.value=tdWeek();e.onchange=()=>{S.tw=+e.value;S.tall=false;redraw('tdsum','tdgames','tdlist','tdmore','tdgrid')}});
$$('#tp').forEach(s=>s.addEventListener('change',()=>{S.tp=s.value;S.tall=false;redraw('tdlist','tdmore')}));
dash.calc('tdpro',{inputs:['td_players','primer'],title:'Touchdown chances with expert picks',description:'Each player’s estimate, marked where the weekly expert write-up likes or avoids him',fn:(players,picks)=>players.map(p=>{const m=picks.find(k=>k.week===p.week&&k.player===p.player);return {...p,pro:m?(m.kind==='start'?'Pro likes him':'Pro avoids him'):''}})});
const tdRows=()=>{const c=dash.data('tdpro');return c.status==='ok'?c.data.filter(r=>r.week===tdWeek()&&(!S.tp||r.pos===S.tp)):[]};
const tdAll=()=>{const c=dash.data('tdpro');return c.status==='ok'?c.data.filter(r=>r.week===tdWeek()):[]};
dash.draw('tdsum',e=>{const r=tdAll();if(!r.length){e.textContent='—';return}const n=r.slice(0,3);
  e.textContent='Best chances: '+n.map(x=>`${x.player} (${x.chance}%)`).join(', ')+'.'});
dash.draw('tdgames',e=>{if(!ready(e,'td_players','games'))return;const all=tdAll(),g=dash.data('games').data.filter(x=>x.week===tdWeek());if(!g.length)return noGames(e);
  const one=x=>{const m=(f,v)=>mark('td_players','key='+encodeURIComponent(x.key),f,v),n=[x.pro,x.status].filter(Boolean).join(' · ');
   return el('div','ml-tp',el('div','',el('span','big',m('chance',x.chance),'%'),el('div','ml-s ml-m',m('fair',x.fair))),el('div','',el('strong','',plink(x.player,x.team)),el('span','ml-s ml-m',` ${x.pos}, ${x.team}`),el('p','ml-s ml-m',m('why',x.why)),n?el('p','ml-s',n):null))};
  const grp=(t,r)=>r.length?[el('div','ml-sub',t),...r.map(one)]:[];
  e.replaceChildren(...g.map(x=>{const r=all.filter(p=>p.game===x.id),top=r.filter(p=>p.pick==='top'),lg=r.filter(p=>p.pick==='long');
   return el('article','ml-card',el('div','ml-top',el('h3','ml-t',`${x.away_name} at ${x.home_name}`),el('span','ml-s ml-m',x.kick)),wxLine(x),...grp('Best chances',top),...grp('Long shots',lg),top.length?null:el('p','ml-m','No player clears 12% here.'))}))});
dash.draw('tdlist',e=>{if(!ready(e,'td_players'))return;e.classList.remove('dash-skeleton');const r=tdRows();if(!r.length){e.replaceChildren(el('p','ml-m','No players to show.'));return}
  const h=(f,l)=>{const t=el('th','',l);t.dataset.field=f;t.scope='col';return t};
  const t=el('table','ml-td',el('thead','',el('tr','',h('player','Player'),h('chance','Chance %'),h('fair','Fair odds'),h('tds','TDs'),h('near','Near goal'))),
   el('tbody','',...(S.tall?r:r.slice(0,20)).map(x=>{const n=[x.snap==null?'':`${x.snap}% of snaps last game`,x.pro,x.status].filter(Boolean).join(' · ');
    const tr=el('tr','',el('td','',el('strong','',plink(x.player,x.team)),el('small','',`${x.pos}, ${x.team} vs ${x.opp}`),n?el('small','',n):null),el('td','big',String(x.chance)),el('td','',x.fair),el('td','',String(x.tds)),el('td','',String(x.near)));tr.dataset.key=x.key;return tr})));
  t.dataset.source='tdpro';t.dataset.rowKey='key';e.replaceChildren(t)});
dash.draw('tdmore',e=>{const n=tdRows().length;if(n<=20||S.tall){e.replaceChildren();return}const b=el('button','ml-btn',`Show all ${n} players`);b.type='button';b.onclick=()=>{S.tall=true;redraw('tdlist','tdmore')};e.replaceChildren(b)});
dash.draw('tdcheck',e=>{const d=ready(e,'td_check');if(!d)return;const h=(f,l)=>{const t=el('th','',l);t.dataset.field=f;t.scope='col';return t};
  const t=el('table','ml-td',el('thead','',el('tr','',h('season','Season'),h('band','Estimate'),h('said','Average estimate %'),h('scored','Actually scored %'),h('n','Player games'))),el('tbody','',...d[0].map(x=>{const tr=el('tr','',el('td','',x.season),el('td','',x.band),el('td','',x.said.toFixed(1)),el('td','',x.scored.toFixed(1)),el('td','',x.n.toLocaleString('en-US')));tr.dataset.key=x.key;return tr})));t.dataset.source='td_check';t.dataset.rowKey='key';e.replaceChildren(t)});
const track=(a,b,ca,cb)=>{const p=r=>(r-1)/31*100,t=el('div','ml-tr'),i=el('i'),bar=el('b'),x=el('u'),y=el('u');t.setAttribute('role','img');t.setAttribute('aria-label',`Rank ${a} against rank ${b} of 32`);
  bar.style.left=Math.min(p(a),p(b))+'%';bar.style.width=Math.abs(p(a)-p(b))+'%';bar.style.background=ca;x.style.left=p(a)+'%';x.style.borderColor=ca;x.style.background=ca;y.style.left=p(b)+'%';y.style.borderColor=cb;t.append(i,bar,y,x);return t};
const pick=r=>{const w='id='+encodeURIComponent(r.id),m=(f,v)=>mark('flags',w,f,v);
  const side=(n,noun,rf,vf,l,unit)=>el('div','',el('div','ml-big','#',m(rf,r[rf])),el('div','ml-s',n+' '+noun),el('div','ml-s ml-m',m(vf,r[vf].toFixed(1)),' '+unit),el('div','ml-s ml-m','Last 4: #',m(l,r[l])));
  const tag=el('span','ml-tag'+(r.strength==='Strong'?' strong':''),r.strength+' '+(/^(QB|RB|TE|WR) /.test(r.fam)?r.fam:r.fam.toLowerCase()));
  const du=r.fam==='Takeaways'?'giveaways a game':r.fam==='Pass rush'?'sacks allowed a game':'allowed a game';
  return el('article','ml-card',el('div','ml-top',el('span','ml-s ml-m',r.opp),tag),
   el('div','ml-vs',side(r.att_name,r.att_noun,'att_rank','att_val','att_l4',r.unit),side(r.dfn_name,r.dfn_noun,'dfn_rank','dfn_val','dfn_l4',du)),
   track(r.att_rank,r.dfn_rank,C()[0],C()[1]),el('p','ml-look',el('strong','','Where to look: '),r.look+'.'),
   r.holds==='no'?el('p','ml-s ml-m ml-look','Recent form disagrees: the gap is under 9 spots over the last four games.'):null)};
dash.draw('picks',e=>{if(!ready(e,'flags','games'))return;const r=chosen();e.replaceChildren(...(r.length?(S.all?r:r.slice(0,6)).map(pick):[el('p','ml-m','No matchup of this type clears the bar this week.')]))});
dash.draw('more',e=>{const n=dash.data('games').status==='ok'?chosen().length:0;if(n<=6||S.all){e.replaceChildren();return}const b=el('button','ml-btn',`Show all ${n} matchups`);b.type='button';b.onclick=()=>{S.all=true;redraw('picks','more')};e.replaceChildren(b)});
dash.draw('games',e=>{const d=ready(e,'games');if(!d)return;const g=d[0].filter(r=>r.week===wkOf());
  if(!g.length){e.replaceChildren(el('p','ml-m','No games left on the schedule.'));return}
  e.replaceChildren(...g.map(r=>{const w='id='+r.id,m=(f,v)=>mark('games',w,f,v);
   const b=el('button','ml-btn','Compare all stats');b.type='button';b.onclick=()=>{S.a=r.away;S.b=r.home;show('compare');redraw('ta','tb','cmp');$$('.ml-tabs')[0]?.scrollIntoView()};
   return el('article','ml-card',el('div','ml-top',el('h3','ml-t',`${r.away_name} at ${r.home_name}`),el('span','ml-s ml-m',r.kick)),
    el('div','ml-line',el('span','',m('line',r.line)),r.total!=null?el('span','','Total ',m('total',r.total)):null,r.away_implied!=null?el('span','ml-m','Implied score: '+r.away+' ',m('away_implied',r.away_implied),', '+r.home+' ',m('home_implied',r.home_implied)):null),
    el('div','',m('summary',r.summary)),r.look?el('p','ml-look',el('strong','','Where to look: '),m('look',r.look),'.'):null,wxLine(r),b)}))});

dash.calc('pro',{inputs:['primer','flags'],title:'Expert picks against the rankings',description:'Each pick checked against the matchup flags for that player’s team',fn:(primer,flags)=>primer.map(p=>{
  const want={QB:['Passing','Scoring'],RB:['RB rushing','Rushing','RB receiving','Scoring'],TE:['TE receiving','Passing','Scoring'],WR:['WR receiving','Passing','Scoring']}[p.pos]||[];
  const f=want.map(k=>flags.find(x=>x.week===p.week&&x.att===p.team&&x.fam===k)).find(Boolean);
  return {key:p.key,week:p.week,kind:p.kind,player:p.player,pos:p.pos,team:p.team,why:p.why,flagged:f?'yes':'no',stat:f?`${f.att_noun} #${f.att_rank} vs ${f.dfn_name} ${f.dfn_noun} #${f.dfn_rank}`:''}}).sort((a,b)=>(a.flagged<b.flagged)-(a.flagged>b.flagged))});
const nowWeek=()=>dash.data('info').data[0]?.week;
dash.draw('brief',e=>{const d=ready(e,'writeup','info');if(!d)return;const w=d[0][0];if(!w){e.replaceChildren(el('p','ml-m','No write-up has been added yet.'));return}
  const old=w.week!==nowWeek();const a=el('a','ml-a','Read the full write-up on FantasyPros');if(/^https:\/\//.test(w.url))a.href=w.url;a.target='_blank';a.rel='noopener';
  e.replaceChildren(...[old?el('p','ml-p',el('strong','',`The week ${nowWeek()??''} write-up is not in yet. This is from week ${w.week}.`)):null,el('p','ml-s ml-m',`${w.title}, by ${w.author}, ${w.date}`),el('p','ml-p',mark('writeup','week='+w.week,'summary',w.summary)),a].filter(Boolean))});
const proList=(e,kind)=>{const c=dash.data('pro');if(c.status==='loading')return;e.classList.remove('dash-skeleton');const r=(c.data||[]).filter(x=>x.kind===kind);
  if(c.status!=='ok'||!r.length){e.replaceChildren(el('p','ml-m',c.status==='ok'?'None listed yet.':'This part could not load its data. Reload to try again.'));return}
  e.replaceChildren(...r.map(x=>{const yes=x.flagged==='yes';return el('article','ml-card ml-pl',el('div','ml-top',el('h3','ml-t',plink(x.player,x.team)),yes?el('span','ml-tag'+(kind==='start'?' strong':''),kind==='start'?'Stats agree':'Stats disagree'):null),
   el('div','ml-s ml-m',`${x.pos}, ${x.team}`),x.why?el('div','ml-s',x.why):null,yes?el('div','ml-s ml-m',x.stat):null)}))};
dash.draw('starts',e=>proList(e,'start'));dash.draw('fades',e=>proList(e,'fade'));

const teams=()=>{const m=new Map();dash.data('ranks').data.forEach(r=>m.set(r.team,r.name));return [...m].sort((a,b)=>a[1]<b[1]?-1:1)};
const pre=()=>{if(S.a)return;const g=dash.data('games').data[0];S.a=g?g.away:'DET';S.b=g?g.home:'CHI'};
for(const [n,k] of [['ta','a'],['tb','b']])dash.draw(n,e=>{const ok=dash.data('ranks').status==='ok';if(dash.data('games').status==='ok')pre();e.replaceChildren(...(ok?teams():[]).map(([t,nm])=>new Option(nm,t)));e.value=S[k];e.onchange=()=>{S[k]=e.value;redraw('cmp')}});
const idx=()=>new Map(dash.data('ranks').data.map(r=>[r.key,r]));
const tint=r=>r<=10?'var(--good)':r>=23?'var(--poor)':'transparent';
const DEC={ypc:2,ypa:2,rush_epa:3,pass_epa:3,rush_td:2,pass_td:2,sacks:2,to:2},fmt=r=>r.value.toFixed(DEC[r.stat]??1);
const STATS=['pts','yds','rush_yds','ypc','rush_epa','rush_td','pass_yds','ypa','pass_epa','pass_td','pass_gross','qb_rush','rb_rush','rb_rec','te_rec','wr_rec','sacks','to'];
dash.draw('cmp',e=>{if(!ready(e,'ranks','games'))return;pre();const m=idx(),nm=Object.fromEntries(teams());
  const cell=r=>{const c=el('div','c','#',mark('ranks','key='+encodeURIComponent(r.key),'rank',r.rank),el('small','',mark('ranks','key='+encodeURIComponent(r.key),'value',fmt(r))));c.style.background=tint(r.rank);return c};
  e.replaceChildren(...(S.a===S.b?[el('p','ml-m','Pick two different teams.')]:[[S.a,S.b],[S.b,S.a]].map(([o,d])=>el('article','ml-card',el('h3','ml-t',`When the ${nm[o]} have the ball`),el('div','ml-top ml-s ml-m',el('span','',nm[o]+' offense'),el('span','',nm[d]+' defense')),
   ...STATS.map(s=>{const a=m.get(`${o} off ${s} ${S.scope}`),b=m.get(`${d} def ${s} ${S.scope}`);return el('div','ml-row',cell(a),el('div','n',a.label,track(a.rank,b.rank,C()[0],C()[1])),cell(b))})))))});
dash.draw('table',e=>{if(!ready(e,'ranks'))return;const m=idx(),k=(t,s)=>m.get(`${t} ${S.side} ${s} ${S.scope}`);
  const T=teams().sort((a,b)=>k(a[0],S.sort).rank-k(b[0],S.sort).rank);
  const head=el('tr','',el('th','','Team'),...STATS.map(s=>{const b=el('button','',k(T[0][0],s).label);b.type='button';b.setAttribute('aria-pressed',S.sort===s);b.onclick=()=>{S.sort=s;redraw('table')};return el('th','',b)}));
  const x=e.scrollLeft;e.replaceChildren(el('table','ml-tb',el('thead','',head),el('tbody','',...T.map(([t,n])=>el('tr','',el('td','',n),...STATS.map(s=>{const r=k(t,s),c=el('td','','#'+r.rank,el('span','r',fmt(r)));c.style.background=tint(r.rank);return c}))))));e.scrollLeft=x});
dash.draw('hist',e=>{const d=ready(e,'history');if(!d)return;
  e.replaceChildren(...d[0].filter(r=>r.scope===S.per).map(r=>{const w='key='+encodeURIComponent(r.key);
   const row=(l,t,c)=>{const p=r[t+'_pct'],s=el('s');s.style.width=(p??0)+'%';s.style.background=c;return el('div','',el('span','',l),el('span','bar',s,el('em')),el('span','',...(p==null?['no games']:[mark('history',w,t+'_pct',p.toFixed(1)),'% ',el('span','ml-m','of ',mark('history',w,t+'_n',r[t+'_n']))])))};
   return el('article','ml-card',el('h3','ml-t',r.fam),el('p','ml-s ml-m ml-look',`${r.period}: ${r.test}`),el('div','ml-hb',row('Strong flag','strong',C()[0]),row('Any flag','flag',C()[0]),row('Top 10, no flag','other','var(--cds-chart-muted,var(--color-fg-muted))')))}))});

// ---- player search ----
// log columns: week, opponent, attempts, pass yds, pass TD, INT, carries, rush yds, rush TD, targets, catches, rec yds, rec TD
const PS={py:['Passing yards',g=>g[3],'pass_gross'],ptd:['Passing TDs',g=>g[4]],pa:['Pass attempts',g=>g[2],'pass_gross'],int:['Interceptions',g=>g[5]],ry:['Rushing yards',g=>g[7],'rush'],car:['Carries',g=>g[6],'rush'],
 rec:['Receptions',g=>g[10],'rec'],rcy:['Receiving yards',g=>g[11],'rec'],tgt:['Targets',g=>g[9],'rec'],rr:['Rush + receiving yards',g=>g[7]+g[11]],td:['Touchdowns scored',g=>g[8]+g[12],'td']};
const PP={QB:['py','ptd','pa','int','ry','td'],RB:['ry','rr','car','rec','rcy','td'],WR:['rcy','rec','tgt','td','rr'],TE:['rcy','rec','tgt','td']};
const plain=t=>t.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/-/g,' ').replace(/[^a-z0-9 ]/g,'');
const P=()=>dash.data('players').data;
const openPlayer=(p,st,line)=>{S.pid=p.id;S.pst=st||null;S.pln=line??null;$$('#pq').forEach(i=>i.value='');show('players');redraw('plist','pcard');scrollTo(0,0)};
function plink(name,team){const p=P().find(x=>x.name===name&&x.team===team);if(!p)return name;const b=el('button','pl-name',name);b.type='button';b.onclick=()=>openPlayer(p);return b}
$$('#pq').forEach(i=>{i.addEventListener('input',()=>redraw('plist'));i.addEventListener('keydown',e=>{if(e.key==='Enter'){$$('.pl-res button')[0]?.click();i.blur()}})});
dash.draw('plist',e=>{const q=plain($$('#pq')[0]?.value||'').trim();if(!q||dash.data('players').status!=='ok'){e.replaceChildren();return}
  const nick=Object.fromEntries(dash.data('slate').data.map(r=>[r.team,r.name])),w=q.split(/\s+/);
  const r=P().filter(p=>{const t=plain(`${p.name} ${p.team} ${nick[p.team]||''} ${p.pos}`);return w.every(x=>(' '+t).includes(' '+x))}).slice(0,8);
  e.replaceChildren(...(r.length?r.map(p=>{const b=el('button','',el('strong','',p.name),el('span','ml-s ml-m',`${p.pos}, ${p.team}`));b.type='button';b.onclick=()=>openPlayer(p);return b}):[el('p','ml-m','No player found with a carry, catch or pass this season.')]))});
dash.draw('pcard',e=>{if(!ready(e,'players','slate','td_players','games','injuries','incentives'))return;const p=P().find(x=>x.id===S.pid);
  if(!p){const top=dash.data('td_players').data.filter(x=>x.week===nowWeek()).slice(0,8).map(x=>P().find(y=>y.name===x.player&&y.team===x.team)).filter(Boolean);
    e.replaceChildren(el('p','ml-p ml-m','See any player’s games, his matchup this week and how often he has cleared a betting line.'),...(top.length?[el('div','ml-sub','Best touchdown chances this week'),el('div','pl-res',...top.map(y=>{const b=el('button','',el('strong','',y.name),el('span','ml-s ml-m',`${y.pos}, ${y.team}`));b.type='button';b.onclick=()=>openPlayer(y);return b}))]:[]));return}
  const g=p.log,n=g.length,avg=f=>g.reduce((s,x)=>s+f(x),0)/n;
  const nx=dash.data('slate').data.filter(r=>r.team===p.team&&r.scope==='season'&&r.played==='no').sort((a,b)=>a.week-b.week)[0];
  const td=nx&&dash.data('td_players').data.find(x=>x.week===nx.week&&x.player===p.name&&x.team===p.team),pro=dash.data('primer').data.find(x=>nx&&x.week===nx.week&&x.player===p.name);
  const lc=p.pos.toLowerCase(),okey=k=>{const s=PS[k][2];return !s||s==='td'?null:s==='rush'?(p.pos==='WR'||p.pos==='TE'?null:'o_'+lc+'_rush'):s==='rec'?(p.pos==='QB'?null:'o_'+lc+'_rec'):'o_'+s};
  const side=el('div','ml-card'),chk=el('div','ml-card');
  const kv=(l,v)=>el('p','ml-look',el('strong','',l+': '),v);
  const rank=k=>{const o=okey(k);return nx&&o&&nx[o]?`${nx.opp_name} rank #${nx[o]} of 32 against ${({pass_gross:'the pass',rush:p.pos+' runs',rec:p.pos+' catches'})[PS[k][2]]} (32 allows the most yards)`:null};
  side.append(...[el('div','ml-top',el('h2','pl-h',p.name),el('span','ml-s ml-m',`${p.pos}, ${p.team}`)),
   p.status?kv('Injury report',p.status):null,
   nx?kv(nx.week_name,`against the ${nx.opp_name}`):el('p','ml-look ml-m','No game left on the schedule.'),
   ...[...new Set(PP[p.pos].map(k=>PS[k][2]&&rank(k)).filter(Boolean))].map(t=>el('p','ml-look',t+'.')),
   td?kv('Touchdown chance',`${td.chance}%, fair odds ${td.fair}. ${td.why||''}`):nx?el('p','ml-look ml-m','No touchdown estimate: he is under 12%, out, or has not played lately.'):null,
   pro?kv('Expert',pro.kind==='start'?'Derek Brown likes him this week.':'Derek Brown would avoid him this week.'):null,
   ...outNote(p,nx),...incNote(p),nx?wxLine(dash.data('games').data.find(x=>x.week===nx.week&&(x.home===p.team||x.away===p.team))):null,
   el('div','ml-sub',`Average over ${n} game${n===1?'':'s'}`),
   el('p','ml-look',PP[p.pos].map(k=>`${PS[k][0]} ${avg(PS[k][1]).toFixed(1)}`).join(', ')+'.')].filter(Boolean));
  const st=el('select','dash-select',...PP[p.pos].map(k=>new Option(PS[k][0],k))),ln=el('input','dash-select'),out=el('div','');st.id='pstat';ln.id='pline';ln.type='number';ln.step='0.5';ln.min='0';ln.inputMode='decimal';ln.style.width='110px';ln.style.minHeight='44px';
  const base=()=>Math.floor(avg(PS[st.value][1]))+.5;
  st.value=S.pst&&PP[p.pos].includes(S.pst)?S.pst:PP[p.pos][0];ln.value=S.pst&&S.pln!=null?S.pln:base();
  const upd=()=>{S.pst=st.value;S.pln=ln.value;const f=PS[st.value][1],L=parseFloat(ln.value),v=g.map(f);if(!Number.isFinite(L)){out.replaceChildren(el('p','ml-m','Type a line to check.'));return}
   const hit=a=>a.filter(x=>x>L).length,box=(t,a)=>el('div','',el('b','',`${hit(a)} of ${a.length}`),el('span','ml-s ml-m',t)),mx=Math.max(L,...v,1)*1.02,rv=g.slice(-10);
   const bars=el('div','pl-bars',...rv.map(x=>{const y=f(x),i=el('i',y>L?'o':'');i.style.height=Math.max(0,y)/mx*128+'px';return el('div','',el('span','',String(y)),i)})),line=el('hr');line.style.bottom=L/mx*128+'px';bars.append(line);bars.setAttribute('role','img');bars.setAttribute('aria-label',`${PS[st.value][0]} by week: `+rv.map(x=>`week ${x[0]}, ${f(x)}`).join('; '));
   const push=v.filter(x=>x===L).length;
   out.replaceChildren(el('div','pl-hits',box('all season',v),box('last 5',v.slice(-5)),box('last 3',v.slice(-3))),...(push?[el('p','ml-s ml-m',`He landed exactly on the line ${push} time${push===1?'':'s'}, not counted as over.`)]:[]),bars,el('div','pl-wk',...rv.map(x=>el('span','',String(x[0])))),el('p','ml-s ml-m ml-look',`Games over the line are blue. The dashed line is ${L}. Weeks are along the bottom${n>10?', last 10 games shown':''}.`))};
  st.onchange=()=>{ln.value=base();upd()};ln.oninput=upd;
  chk.append(el('h3','ml-t','How often does he go over?'),el('div','ml-ctl',el('label','','Stat',st),el('label','','Line',ln)),out,el('p','ml-s ml-m','Past games only, and a handful of games is a small sample. The line starts near his average, so type in your sportsbook’s number.'));
  const H=p.pos==='QB'?[['Pass yds',3],['TD',4],['INT',5],['Rush yds',7],['Rush TD',8]]:p.pos==='RB'?[['Carries',6],['Rush yds',7],['Rush TD',8],['Catches',10],['Rec yds',11],['Rec TD',12]]:[['Targets',9],['Catches',10],['Rec yds',11],['Rec TD',12],['Rush yds',7]];
  const dv=nx?defCard(p,nx):null;
  const log=el('div','ml-card',el('h3','ml-t','Game log'),(dash.data('info').data[0]?.early||[]).some(id=>id.split('_').slice(2).includes(p.team))?el('p','ml-s ml-m ml-look','The latest game uses early stats, which are replaced when the finished ones post.'):null,el('div','pl-log',el('table','ml-td',el('thead','',el('tr','',el('th','','Week'),...H.map(h=>el('th','',h[0])))),el('tbody','',...g.slice().reverse().map(x=>el('tr','',el('td','',`${x[0]} vs ${x[1]}`),...H.map(h=>el('td','',String(x[h[1]])))))))));
  upd();e.replaceChildren(el('div','pl-grid',side,chk),el('div','pl-grid',...[dv,log].filter(Boolean)));e.lastChild.style.marginTop='12px'});

// ---- how the opponent has done against his position ----
function defCard(p,nx){const w=new Map();for(const x of P())if(x.pos===p.pos)for(const g of x.log)if(g[1]===nx.opp){if(!w.has(g[0]))w.set(g[0],[]);w.get(g[0]).push([x,g])}
  const k=p.pos==='QB'?g=>g[3]:p.pos==='RB'?g=>g[7]+g[11]:g=>g[11],lab=p.pos==='QB'?'Pass yds':p.pos==='RB'?'Rush + rec yds':'Rec yds',t=p.pos==='QB'?g=>g[4]:g=>g[8]+g[12];
  const r=[...w].sort((a,b)=>b[0]-a[0]).slice(0,6).map(([wk,a])=>[wk,...a.sort((x,y)=>k(y[1])-k(x[1]))[0]]);if(!r.length)return null;
  const av=r.reduce((s,x)=>s+k(x[2]),0)/r.length,tdn=r.filter(x=>t(x[2])>0).length;
  return el('div','ml-card',el('h3','ml-t',`Top ${p.pos} against the ${nx.opp_name}, last ${r.length} games`),el('p','ml-look',`The best ${p.pos} each week averaged ${Math.round(av)} yards and ${p.pos==='QB'?'threw':'scored'} a touchdown in ${tdn} of ${r.length}.`),
   el('table','ml-td',el('thead','',el('tr','',el('th','','Player'),el('th','','Week'),el('th','',lab),el('th','','TD'))),el('tbody','',...r.map(([wk,x,g])=>el('tr','',el('td','',plink(x.name,x.team),el('small','',x.team)),el('td','',String(wk)),el('td','',String(k(g))),el('td','',String(t(g))))))))}
// ---- injuries ----
const work=x=>x.pos==='QB'?`${x.attempts} passes a game`:x.pos==='RB'?`${x.carries} carries and ${x.targets} targets a game`:`${x.targets} targets a game`;
const gainText=(x,g)=>`${g.before} to ${g.after} ${x.pos==='QB'?'passes':x.pos==='RB'?'carries and targets':'targets and carries'} (${g.n} game${g.n===1?'':'s'})`;
function outNote(p,nx){const r=dash.data('injuries').data.filter(x=>x.team===p.team&&x.status!=='Questionable'&&x.name!==p.name).map(x=>[x,x.gain.find(g=>g.name===p.name)]).filter(x=>x[1]);
  return nx?r.slice(0,2).map(([x,g])=>el('p','ml-look',el('strong','',`With ${x.name} out: `),`his work has gone from ${gainText(x,g)}.`)):[]}
dash.draw('inj',e=>{if(!ready(e,'injuries','players','games'))return;const d=dash.data('injuries').data;if(!d.length){e.replaceChildren(el('p','ml-m','No regulars listed as out right now.'));return}
  e.replaceChildren(...d.map(x=>el('article','ml-card',el('div','ml-top',el('h3','ml-t',plink(x.name,x.team)),el('span','ml-tag'+(x.status==='Questionable'||x.status==='Missed last game'?'':' strong'),x.status)),el('div','ml-s ml-m',`${x.pos}, ${x.team}, week ${x.week} against ${x.opp}. ${work(x)}.`),
   ...(x.gain.length?[el('div','ml-sub',x.status==='Questionable'?'If he sits':'More work without him'),...x.gain.map(g=>el('p','ml-look',plink(g.name,g.team),el('span','ml-m',': '+gainText(x,g))))]:x.next.length?[el('p','ml-look',el('strong','','Next in line: '),x.next.join(', ')+(x.missed?'. No clear change in the games he missed.':'. He has not missed a game, so there is nothing to compare.'))]:[]))))});
// ---- weather at kickoff, outdoor stadiums only ----
function wxLine(x){if(!x||x.outdoor!=='yes')return null;const d=dash.data('weather');if(d.status!=='ok')return null;const w=d.data.find(y=>y.id===x.id);if(!w)return x.sort>etNow()?el('p','ml-look ml-s ml-m','Weather: outdoor game, no forecast available yet.'):null;
  const wet=w.p>=30?`, ${w.p}% chance of ${w.s>0?'snow':'rain'}`:'',note=w.w>=20?' Teams have thrown for about 36 fewer yards than usual in wind this strong.':w.w>=15?' Teams have thrown for about 20 fewer yards than usual in wind like this.':'';
  return el('p','ml-look ml-s',el('strong','','Weather: '),`${w.t}°F, wind up to ${w.w} mph${w.g>=w.w+10?` (gusts ${w.g})`:''}${wet}.`,note?el('strong','',note):null,el('span','ml-m',` Forecast from ${w.at}.`))}
// ---- results ----
S.rk='td';S.rw=null;$$('#rk').forEach(x=>x.addEventListener('change',()=>{S.rk=x.value;redraw('rlist')}));
const RS=()=>dash.data('results').data,graded=a=>a.filter(x=>x.result==='hit'||x.result==='miss');
const etNow=()=>new Date().toLocaleString('sv-SE',{timeZone:'America/New_York'}).slice(0,16).replace(' ','');
const started=x=>x.result||!dash.data('games').data.some(g=>g.id===x.game&&g.sort>etNow());
const pastRate=a=>{const h=dash.data('history').data.filter(x=>x.scope==='past');return a.reduce((s,x)=>{const f=h.find(y=>y.fam===x.fam);return s+(f?(x.tier==='Strong'?f.strong_pct:f.flag_pct)||0:0)},0)/100};
const groups=()=>{const d=RS();return [['Best touchdown chances','td','top'],['Touchdown long shots','td','long'],['Strong matchups','mu','Strong'],['Good matchups','mu','Good']].map(([l,k,t])=>{const a=graded(d.filter(x=>x.kind===k&&x.tier===t)),h=a.filter(x=>x.result==='hit').length;return {l,k,n:a.length,h,e:k==='td'?a.reduce((s,x)=>s+x.chance,0)/100:pastRate(a)}})};
dash.draw('rsum',e=>{if(dash.data('results').status!=='ok'){e.textContent='—';return}const g=groups(),t=k=>g.filter(x=>x.k===k).reduce((s,x)=>[s[0]+x.h,s[1]+x.n],[0,0]),[a,b]=t('td'),[c,d]=t('mu'),w=RS().filter(x=>!x.result&&started(x)).length;
  e.textContent=b+d?`So far: ${a} of ${b} touchdown picks and ${c} of ${d} matchups have hit.${w?` ${w} more ${w===1?'is':'are'} in progress or waiting on stats.`:''}${b+d<100?' That is too few to judge yet.':''}`:'No picks have been graded yet.'});
dash.draw('rtable',e=>{if(!ready(e,'results','history','games'))return;const T=(...c)=>el('tr','',...c);
  e.replaceChildren(el('table','rs-t',el('thead','',T(el('th','','Pick type'),el('th','','Hit'),el('th','','Expected'),el('th','','Graded'),el('th','','Hit rate'))),el('tbody','',...groups().map(x=>T(el('td','',x.l),el('td','',String(x.h)),el('td','',x.n?x.e.toFixed(1):'—'),el('td','',String(x.n)),el('td','',x.n?Math.round(100*x.h/x.n)+'%':'—'))))))});
dash.draw('rw',e=>{const ok=dash.data('results').status==='ok'&&dash.data('games').status==='ok',w=ok?[...new Set(RS().filter(started).map(x=>x.week))].sort((a,b)=>b-a):[];if(S.rw==null&&w.length)S.rw=w[0];e.replaceChildren(...w.map(k=>new Option('Week '+k,k)));e.value=S.rw;e.onchange=()=>{S.rw=+e.value;redraw('rlist')}});
dash.draw('rlist',e=>{if(!ready(e,'results','games','players'))return;const all=RS().filter(started),wk=S.rw??Math.max(...all.map(x=>x.week)),r=all.filter(x=>x.week===wk&&x.kind===S.rk);
  if(!r.length){e.replaceChildren(el('p','ml-m','No picks here yet.'));return}const by=new Map();r.forEach(x=>{if(!by.has(x.game))by.set(x.game,[]);by.get(x.game).push(x)});
  const word={hit:'Hit',miss:'Miss',void:'Out',push:'Push'};
  e.replaceChildren(...[...by].map(([g,a])=>{const [,,aw,hm]=g.split('_');return el('article','ml-card',el('h3','ml-t',`${aw} at ${hm}`),...a.map(x=>el('div','rs-r',el('b',x.result==='hit'||x.result==='miss'?x.result:'wait',word[x.result]||'Waiting'),x.kind==='td'?el('span','',plink(x.player,x.team),el('span','ml-s ml-m',` ${x.chance}%${x.tier==='long'?', long shot':''}${x.early&&x.result?' (early stats)':''}`)):
    el('span','',`${x.name} ${/^(QB|RB|TE|WR) /.test(x.fam)?x.fam:x.fam.toLowerCase()}`,el('span','ml-s ml-m',` #${x.att_rank} vs #${x.dfn_rank}. ${x.actual==null?`Needs over ${x.bar}`:`Had ${x.actual}, needed over ${x.bar}${x.early?' (early stats)':''}`}`)))))}))});

// ---- contract incentives ----
const IN={rec:[g=>g[10],n=>n===1?'catch':'catches','rec','receptions'],rcy:[g=>g[11],n=>'receiving yard'+(n===1?'':'s'),'rcy','receiving yards'],rctd:[g=>g[12],n=>'receiving TD'+(n===1?'':'s'),'td','receiving TDs'],rutd:[g=>g[8],n=>'rushing TD'+(n===1?'':'s'),'td','rushing TDs'],
 ry:[g=>g[7],n=>'rushing yard'+(n===1?'':'s'),'ry','rushing yards'],py:[g=>g[3],n=>'passing yard'+(n===1?'':'s'),'py','passing yards'],scr:[g=>g[7]+g[11],n=>'rushing + receiving yard'+(n===1?'':'s'),'rr','rushing + receiving yards'],td:[g=>g[8]+g[12],n=>'touchdown'+(n===1?'':'s'),'td','touchdowns']};
const cash=v=>v>=1e6?'$'+(v/1e6).toFixed(v%1e6?1:0)+'M':'$'+Math.round(v/1e3)+'K';
// chance of getting there: every mix of his own games over the games left
const reach=(v,need,left)=>{let d=new Map([[0,1]]);for(let i=0;i<left;i++){const e=new Map();for(const [a,p] of d)for(const x of v){const k=Math.min(need,a+x);e.set(k,(e.get(k)||0)+p/v.length)}d=e}return d.get(need)||0};
const incs=()=>{const yr=dash.data('info').data[0]?.season,out=new Map(dash.data('injuries').data.map(x=>[x.team+x.name,x.status]));
  return dash.data('incentives').data.filter(x=>x.season===yr).map(x=>{const p=P().find(y=>y.name===x.player&&y.team===x.team),f=IN[x.stat];if(!p||!f)return null;const v=p.log.map(f[0]),now=v.reduce((a,b)=>a+b,0),need=Math.max(0,x.target-now),st=out.get(p.team+p.name)||'';
    return {...x,p,f,now,need,st,gone:/^(Out|Doubtful|Injured reserve)$/.test(st),one:need?v.filter(y=>y>=need).length:0,n:v.length,pct:need&&p.left?Math.round(100*reach(v,need,p.left)):0}}).filter(Boolean)};
const incText=x=>`${x.need} ${x.f[1](x.need)}`;
function incNote(p){return incs().filter(x=>x.p.id===p.id&&x.need&&p.left).map(x=>el('p','ml-look',el('strong','','Contract bonus: '),`${incText(x)} from ${cash(x.amount)}.`))}
const hot=x=>x.need&&!x.gone&&x.p.left&&x.one/x.n>=.25;
dash.draw('insum',e=>{if(['incentives','players','injuries','info'].some(i=>dash.data(i).status!=='ok')){e.textContent='—';return}const a=incs(),h=a.filter(x=>hot(x)&&x.amount>=2e5).sort((x,y)=>y.amount*y.one/y.n-x.amount*x.one/x.n).slice(0,3);
  e.textContent=h.length?'Best mix of close and big money: '+h.map(x=>`${x.player} needs ${incText(x)} for ${cash(x.amount)}`).join('; ')+'.':a.length?'No big bonuses are one good game away right now.':'No incentives are being tracked right now.'});
dash.draw('inc',e=>{if(!ready(e,'incentives','players','injuries','info'))return;const a=incs(),by=new Map();a.filter(x=>x.need&&x.p.left).forEach(x=>{if(!by.has(x.p.id))by.set(x.p.id,[]);by.get(x.p.id).push(x)});
  const G=[['One good game away',[]],['Within reach by the end of the season',[]],['Long shots',[]],['Out right now',[]]];
  for(const l of by.values()){l.sort((x,y)=>y.pct-x.pct);G[l[0].gone?3:l.some(hot)?0:l.some(x=>x.pct>=20)?1:2][1].push(l)}
  const worth=l=>Math.max(...l.map(x=>x.amount*Math.max(x.one/x.n,.01)));
  const card=l=>{const p=l[0].p;return el('article','ml-card',el('div','ml-top',el('h3','ml-t',plink(p.name,p.team)),l[0].st?el('span','ml-tag',l[0].st):l.some(x=>hot(x)&&x.amount>=25e4)?el('span','ml-tag strong','Big money, close'):null),el('div','ml-s ml-m',`${p.pos}, ${p.team}. ${p.left} game${p.left===1?'':'s'} left.`),
    ...l.map(x=>{const i=el('i');i.style.width=Math.min(100,100*x.now/x.target)+'%';const b=el('button','pl-name ml-s','Check this line');b.type='button';b.onclick=()=>openPlayer(p,x.f[2],x.need-.5);
     return el('div','in-r',el('div','in-top',el('b','',`Needs ${incText(x)}`),el('b','',cash(x.amount)+(x.type==='raise'?' raise':''))),el('div','in-bar',i),el('p','ml-s ml-m',`${x.now} of ${x.target} ${x.f[3]}. He has done that in one game ${x.one} of ${x.n} times.${x.gone?'':` ${x.pct>=99?'Better than 99%':x.pct<1?'Under 1%':'About '+x.pct+'%'} to get there by season’s end.`}`),x.gone?null:b)}))};
  const done=a.filter(x=>!x.need);
  e.replaceChildren(...G.filter(g=>g[1].length).flatMap(([t,l])=>[el('h3','ml-t in-h',t),...l.sort((x,y)=>worth(y)-worth(x)).map(card)]),...(done.length?[el('h3','ml-t in-h','Already earned'),el('p','in-h',done.map(x=>`${x.player}, ${cash(x.amount)}${x.type==='raise'?' raise':''} for ${x.target} ${x.f[3]}`).join('; ')+'.')]:[]),...(a.length?[]:[el('p','ml-m','No incentives are being tracked right now.')]))});

// ---- parlay builder ----
const PB={target:500,legs:null,lock:new Set(),book:'',note:'',old:[]};
const LS={td:()=>'to score a touchdown',rec:x=>`${x.line}+ catches`,rcy:x=>`${x.line}+ receiving yards`,ry:x=>`${x.line}+ rushing yards`,py:x=>`${x.line}+ passing yards`,ptd:x=>`${x.line}+ passing TD${x.line>1?'s':''}`,win:()=>'to win'};
const LG={td:g=>g[8]+g[12],rec:g=>g[10],rcy:g=>g[11],ry:g=>g[7],py:g=>g[3],ptd:g=>g[4]};
const amer=p=>{const o=p>=.5?-100*p/(1-p):100*(1-p)/p,r=Math.abs(o)>=1000?50:Math.abs(o)>=300?10:5,v=Math.round(o/r)*r;return v>0?'+'+v:String(v)};
const teamName=t=>dash.data('slate').data.find(r=>r.team===t)?.name||t;
const legKey=x=>[x.game,x.player||x.team,x.s,x.line].join('|');
const oppRank=x=>{const r=dash.data('slate').data.find(r=>r.week===x.week&&r.team===x.team&&r.scope==='season');if(!r)return null;const pos=x.pos.toLowerCase(),k={td:x.pos==='QB'?'o_td_qb_rush':x.pos==='RB'?'o_td_rb_rush':`o_td_${pos}_rec`,rec:`o_${pos}_rec`,rcy:`o_${pos}_rec`,ry:`o_${pos}_rush`,py:'o_pass_gross',ptd:'o_td_pass'}[x.s];return k?r[k]:null};
// legs on the board, each with the reasons for and against it
function legsFor(week){const now=etNow(),live=new Set(dash.data('games').data.filter(g=>g.week===week&&g.sort>now).map(g=>g.id)),kinds=new Set($$('[data-pk]').filter(i=>i.checked).flatMap(i=>i.dataset.pk.split(' ')));
  const byP=new Map(P().map(p=>[p.name+p.team,p])),pro=dash.data('primer').data,wx=new Map(dash.data('weather').data.map(w=>[w.id,w])),bonus=incs();
  return dash.data('legs').data.filter(x=>live.has(x.game)&&kinds.has(x.s)).map(x=>{const why=[];let q=0;const p=byP.get(x.player+x.team),r=x.s==='win'?null:oppRank(x),e=pro.find(k=>k.week===x.week&&k.player===x.player),w=wx.get(x.game);let hit=null;
    if(p){const v=p.log.map(LG[x.s]),l=v.slice(-5);hit=v.filter(y=>y>=x.line).length;why.push(`He has done it in ${hit} of ${v.length} games, ${l.filter(y=>y>=x.line).length} of the last ${l.length}.`)}
    if(r){const what=x.s==='td'?(x.pos==='RB'||x.pos==='QB'?`${x.pos} rushing touchdowns`:`touchdown catches by ${x.pos}s`):x.s==='py'?'passing yards':x.s==='ptd'?'passing touchdowns':x.s==='ry'?`${x.pos} rushing yards`:`${x.pos} receiving yards`;if(r>=23){q+=x.s==='td'?0:1;why.push(`Good matchup: ${teamName(x.opp)} rank #${r} of 32 against ${what}.`)}else if(r<=8){q-=x.s==='td'?0:1.5;why.push(`Tough matchup: ${teamName(x.opp)} rank #${r} against ${what}.`)}}
    if(e){q+=e.kind==='start'?.7:-2;why.push(e.kind==='start'?'Derek Brown likes him this week.':'Derek Brown would avoid him this week.')}
    if(w&&w.w>=15&&/^(rec|rcy|py|ptd)$/.test(x.s)){q-=1.5;why.push(`Wind up to ${w.w} mph could hurt passing.`)}
    if(x.q){q-=4;why.push('Listed as questionable.')}
    if(p&&bonus.some(b=>b.p.id===p.id&&b.need&&b.amount>=2e5&&({rec:'rec',rcy:'rcy',ry:'ry',rctd:'td',rutd:'td',td:'td',py:'py'})[b.stat]===x.s)){q+=.4;why.push('Has a contract bonus tied to this stat.')}
    if(x.s==='win')why.push(`Listed at ${x.odds>0?'+':''}${x.odds} on the moneyline.`);
    return {...x,p:x.p/100,q,why,k:legKey(x)}})}
// with no leg count chosen, use fewer legs when the kinds picked are long shots on their own (touchdowns)
function craft(week,target,n,same,keep,avoid){if(n)return craftN(week,target,n,same,keep,avoid);const goal=100/(100+target),off=r=>Math.abs(Math.log(r.p/r.goal));let best=null;
  for(let w=Math.max(2,keep.length+1,Math.min(6,Math.round(Math.log(goal)/Math.log(.6))));w>=Math.max(2,keep.length);w--){const r=craftN(week,target,w,same,keep,avoid);if(r&&(!best||off(r)<off(best)))best=r;if(best&&off(best)<.1)break}return best}
function craftN(week,target,n,same,keep,avoid){const all=legsFor(week),by=new Map();all.forEach(x=>{if(!by.has(x.game))by.set(x.game,[]);by.get(x.game).push(x)});
  const goal=100/(100+target);keep=keep.map(k=>all.find(x=>x.k===k)).filter(Boolean);if(by.size===1)same=true;
  const want=n||Math.max(2,keep.length+1,Math.min(6,Math.round(Math.log(goal)/Math.log(.6)))),clash=(x,c)=>c.some(y=>y.game===x.game&&(!same||(y.player&&y.player===x.player)||y.s==='win'&&x.s==='win'||y.s==='td'&&x.s==='td'&&y.team===x.team));
  if(keep.length>=want&&keep.length)return {legs:keep,p:keep.reduce((a,x)=>a*x.p,1),same,goal};
  const good=all.filter(x=>x.q>-3),pool=good.length>=want?good:all;let best=null;if(!pool.length)return null;
  for(let t=0;t<4000;t++){const c=keep.slice();let ok=true;while(c.length<want-1){let x=null;for(let i=0;i<12;i++){const y=pool[Math.random()*pool.length|0];if(!clash(y,c)&&(!x||y.q>x.q&&Math.random()<.7))x=y}if(!x){ok=false;break}c.push(x)}if(!ok)continue;
    const have=c.reduce((a,x)=>a*x.p,1),need=goal/have;if(need>.93||need<.22)continue;let z=null,zs=-9;for(let i=0;i<60;i++){const y=pool[Math.random()*pool.length|0];if(clash(y,c))continue;const s=-8*Math.abs(Math.log(y.p/need))+y.q*.5;if(s>zs){zs=s;z=y}}if(!z)continue;c.push(z);
    const p=have*z.p,s=-10*Math.max(0,Math.abs(Math.log(p/goal))-.05)+c.reduce((a,x)=>a+x.q,0)/c.length-1.2*c.filter(x=>avoid.has(x.k)&&!keep.includes(x)).length-.6*(c.length-new Set(c.map(x=>x.s)).size)/c.length+Math.random()*.4;if(!best||s>best.s)best={legs:c,p,s,same,goal}}
  return best}
const pbWeek=()=>PB.week??dash.data('legs').data.reduce((a,x)=>Math.min(a,x.week),99);
function build(){if(['legs','games','players','slate'].some(i=>dash.data(i).status!=='ok'))return;const own=parseInt($$('#pbo')[0]?.value,10),t=own>=100?Math.min(own,20000):PB.target,n=+($$('#pbn')[0]?.value||0);
  const r=craft(pbWeek(),t,n,!!$$('#pbs')[0]?.checked,(PB.legs||[]).filter(x=>PB.lock.has(x.k)).map(x=>x.k),new Set((PB.legs||[]).map(x=>x.k)));PB.asked=t;PB.book='';
  if(!r){PB.legs=null;PB.note='No parlay fits those choices. Try more kinds of legs, a different number of legs or another payout.'}else{PB.legs=r.legs;PB.same=r.legs.length>new Set(r.legs.map(x=>x.game)).size;PB.note=Math.abs(Math.log(r.p/r.goal))>.15?'This is the closest match those choices allow.':''}
  PB.lock=new Set([...PB.lock].filter(k=>PB.legs?.some(x=>x.k===k)));redraw('parlay')}
function swap(x){const keep=PB.legs.filter(y=>y!==x).map(y=>y.k),n=PB.legs.length,r=craft(pbWeek(),PB.asked,n,PB.same||!!$$('#pbs')[0]?.checked,keep,new Set([x.k]));if(r&&r.legs.length===n&&!r.legs.some(y=>y.k===x.k)){PB.legs=r.legs;PB.same=r.legs.length>new Set(r.legs.map(y=>y.game)).size;PB.note=Math.abs(Math.log(r.p/r.goal))>.15?'The payout moved with that swap.':''}else PB.note='No other leg fits there at that payout.';PB.lock.delete(x.k);PB.book='';redraw('parlay')}
$$('[data-pt]').forEach((b,i,all)=>b.addEventListener('click',()=>{PB.target=+b.dataset.pt;all.forEach(o=>o.setAttribute('aria-pressed',o===b));$$('#pbo').forEach(o=>o.value='')}));
$$('#pbo').forEach(i=>i.addEventListener('input',()=>$$('[data-pt]').forEach(b=>b.setAttribute('aria-pressed',!i.value&&+b.dataset.pt===PB.target))));
$$('#pbgo').forEach(b=>b.addEventListener('click',build));
dash.draw('pbw',e=>{const now=etNow(),g=dash.data('games').data.filter(x=>x.sort>now),w=weeksOf(g).sort((a,b)=>a[0]-b[0]);if(PB.week==null&&w.length)PB.week=(w.find(([k])=>g.filter(x=>x.week===k).length>=3)||w[0])[0];
  e.replaceChildren(...w.map(([k,n])=>{const c=g.filter(x=>x.week===k).length;return new Option(`${n} (${c} game${c===1?'':'s'})`,k)}));e.value=PB.week;e.onchange=()=>{PB.week=+e.value;PB.legs=null;PB.note='';PB.lock.clear();redraw('parlay')}});
dash.draw('parlay',e=>{if(!PB.legs){e.replaceChildren(PB.note?el('p','ml-p',PB.note):'');return}
  const L=PB.legs,p=L.reduce((a,x)=>a*x.p,1),odds=1/p,one=Math.round(1/p),pays=v=>'$'+v.toLocaleString('en-US',{maximumFractionDigits:0});
  const out=el('p','ml-look'),inp=el('input','dash-select');inp.type='number';inp.inputMode='numeric';inp.placeholder=amer(p);inp.style.cssText='width:130px;min-height:44px';inp.value=PB.book;
  const judge=()=>{PB.book=inp.value;const v=parseInt(inp.value,10);if(!Number.isFinite(v)||Math.abs(v)<100){out.textContent='';return}const d=v>0?1+v/100:1+100/-v,ev=Math.round((p*d-1)*100);
    out.replaceChildren(el('strong','',ev>=3?'Better than fair. ':ev>-3?'About fair. ':'Worse than fair. '),ev===0?'By these estimates, you would break even over many bets.':`By these estimates, betting $100 on this over and over would ${ev>0?'make':'lose'} about $${Math.abs(ev)} each time.`,PB.same&&ev>0?' Legs from one game are not independent, so do not trust that edge.':'',!PB.same&&ev>=25?' An edge that big usually means the sportsbook knows something, such as an injury. Check the news first.':'')};
  inp.oninput=judge;
  const leg=x=>{const pl=x.player&&P().find(y=>y.name===x.player&&y.team===x.team),lk=el('button','',PB.lock.has(x.k)?'Kept':'Keep'),sw=el('button','','Swap');lk.type=sw.type='button';lk.setAttribute('aria-pressed',PB.lock.has(x.k));lk.onclick=()=>{PB.lock.has(x.k)?PB.lock.delete(x.k):PB.lock.add(x.k);redraw('parlay')};sw.onclick=()=>swap(x);
   return el('div','pb-leg',el('div','pb-row',el('b','',pl?plink(x.player,x.team):teamName(x.team),' ',LS[x.s](x)),el('span','',`${Math.round(100*x.p)}%`)),el('p','ml-s ml-m',`${x.player?`${x.pos}, ${x.team}`:x.team} against ${x.opp}. Fair price ${amer(x.p)}.`),...x.why.map(t=>el('p','ml-s ml-m',t)),el('div','pb-act',lk,sw))};
  const again=el('button','ml-btn','Try another');again.type='button';again.onclick=build;const copy=el('button','ml-btn','Copy legs');copy.type='button';copy.onclick=()=>navigator.clipboard?.writeText(L.map(x=>`${x.player||teamName(x.team)} ${LS[x.s](x)}`).join('\n')+`\nFair price ${amer(p)}`).then(()=>copy.textContent='Copied',()=>copy.textContent='Could not copy');
  const fr=String((1/p)<10?(1/p).toFixed(1):one).replace(/\.0$/,'');
  e.replaceChildren(el('article','ml-card',el('div','pb-num',el('div','',el('b','',amer(p)),el('span','ml-s ml-m','fair price')),el('div','',el('b','',(100*p).toFixed(p<.1?1:0)+'%'),el('span','ml-s ml-m',`chance, about 1 in ${fr}`)),el('div','',el('b','',pays(10*odds)),el('span','ml-s ml-m','back on $10'))),
   PB.note?el('p','ml-look',PB.note):'',PB.same?el('p','ml-look',el('strong','','Same-game legs: '),'they rise and fall together, so this chance is rough and your sportsbook will price it differently.'):'',
   ...L.map(leg),el('div','pb-leg',el('div','ml-ctl',el('label','','What does your sportsbook pay?',inp)),out,el('p','ml-s ml-m','It will usually offer less than the fair price. Check that every player is active first.')),again,' ',copy));judge()});
}
