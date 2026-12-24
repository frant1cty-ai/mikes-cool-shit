"""Downloads NFL (nflverse) and F1 (f1db) data and writes site/data.json. Headlines come from news.json."""
import csv,json,subprocess,sys,os,datetime as D,collections as C,zipfile,io
from zoneinfo import ZoneInfo
S=str((D.date.today()-D.timedelta(days=258)).year);ME='MIN';NV='https://github.com/nflverse/nflverse-data/releases/download/'
SRC={'games.csv':'https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv','teams.csv':'https://raw.githubusercontent.com/nflverse/nfldata/master/data/teams.csv',
'week.csv':NV+f'stats_player/stats_player_week_{S}.csv','roster.csv':NV+f'rosters/roster_{S}.csv','inj.csv':NV+f'injuries/injuries_{S}.csv','team.csv':NV+f'stats_team/stats_team_reg_{S}.csv',
'f1.zip':'https://github.com/f1db/f1db/releases/latest/download/f1db-csv.zip'}
os.chdir(os.path.dirname(os.path.abspath(__file__)));os.makedirs('cache',exist_ok=True);os.makedirs('site',exist_ok=True)
for f,u in SRC.items(): subprocess.run(['curl','-sSfL','--retry','3','-m','120','-o','cache/'+f,u],check=True)
R=lambda f:list(csv.DictReader(open('cache/'+f,encoding='utf-8')))
n=lambda x,k:float(x.get(k) or 0)
teams={x['team']:x for x in R('teams.csv') if x['season']==S}
nick=lambda t:teams[t]['nickname'];full=lambda t:teams[t]['full']
DIV={'NFC East':'DAL NYG PHI WAS','NFC North':'CHI DET GB MIN','NFC South':'ATL CAR NO TB','NFC West':'ARI LA SF SEA'}
DIV={k:v.split() for k,v in DIV.items()};NFC={t:d for d,v in DIV.items() for t in v}
G=[x for x in R('games.csv') if x['season']==S]
reg=[x for x in G if x['game_type']=='REG' and x['home_score']!='']
log=C.defaultdict(list)
for x in reg:
  h,a,hs,as_=x['home_team'],x['away_team'],int(x['home_score']),int(x['away_score'])
  for t,o,p,q in((h,a,hs,as_),(a,h,as_,hs)): log[t].append((o,1 if p>q else .5 if p==q else 0,p,q))
pct=lambda l:sum(r[1] for r in l)/len(l) if l else 0
def rec(l):
  w=sum(r[1]==1 for r in l);t=sum(r[1]==.5 for r in l);s=f'{w}-{len(l)-w-t}';return s+(f'-{t}' if t else '')
def key(t,group):
  L=log[t];oth=set(group)-{t}
  h=[r for r in L if r[0] in oth]
  same=len({NFC[x] for x in group})==1
  # wild-card head-to-head only counts as a two-team meeting or a full sweep
  hv=pct(h) if h and (same or len(group)==2) else (1 if len({r[0] for r in h})==len(oth) and pct(h)==1 else 0 if len({r[0] for r in h})==len(oth) and pct(h)==0 else .5)
  conf=pct([r for r in L if r[0] in NFC]);dv=pct([r for r in L if NFC.get(r[0])==NFC[t]])
  won=[r[0] for r in L if r[1]==1]
  sov=sum(pct(log[o]) for o in won)/max(1,len(won));sos=sum(pct(log[r[0]]) for r in L)/max(1,len(L))
  return (hv,)+((dv,) if same else ())+(conf,sov,sos)
def order(ts):
  ts=list(ts);out=[]
  while ts:
    b=max(pct(log[t]) for t in ts);g=[t for t in ts if pct(log[t])==b]
    if len(g)>1:   # only the best-placed team per division enters a cross-division tie
      best=[]
      for d in {NFC[t] for t in g}:
        dg=[t for t in g if NFC[t]==d];best.append(max(dg,key=lambda t:key(t,dg)))
      g=best
    w=max(g,key=lambda t:key(t,g)) if len(g)>1 else g[0]
    out.append(w);ts.remove(w)
  return out
dv={d:order(v) for d,v in DIV.items()};lead=order([v[0] for v in dv.values()]);seeds=lead+order([t for t in NFC if t not in lead])
def streak(l):
  r=[x[1] for x in l];k=0
  while k<len(r) and r[-1-k]==r[-1]:k+=1
  return ('W' if r[-1]==1 else 'L' if r[-1]==0 else 'T')+str(k)
row=lambda t:dict(t=t,name=nick(t),rec=rec(log[t]),pf=sum(r[2] for r in log[t]),pa=sum(r[3] for r in log[t]),conf=rec([r for r in log[t] if r[0] in NFC]),div=rec([r for r in log[t] if NFC.get(r[0])==NFC[t]]),st=streak(log[t]),dv=NFC[t])
W=[x for x in R('week.csv') if x['team']==ME]
tkl=lambda x:n(x,'def_tackles_solo')+n(x,'def_tackles_with_assist')+n(x,'def_tackle_assists')
i=lambda v:int(v) if v==int(v) else v
def best(rows,k):
  r=max(rows,key=lambda x:n(x,k),default=None);return r if r and n(r,k)>0 else None
def leaders(gid):
  r=[x for x in W if x['game_id']==gid];o=[]
  p=best(r,'passing_yards');q=best(r,'rushing_yards');c=best(r,'receiving_yards');s=best(r,'def_sacks')
  if p:o.append([p['player_display_name'],f"{i(n(p,'completions'))}/{i(n(p,'attempts'))}, {i(n(p,'passing_yards'))} yds, {i(n(p,'passing_tds'))} TD, {i(n(p,'passing_interceptions'))} INT"])
  if q:o.append([q['player_display_name'],f"{i(n(q,'carries'))} carries, {i(n(q,'rushing_yards'))} yds, {i(n(q,'rushing_tds'))} TD"])
  if c:o.append([c['player_display_name'],f"{i(n(c,'receptions'))} catches, {i(n(c,'receiving_yards'))} yds, {i(n(c,'receiving_tds'))} TD"])
  if s:v=n(s,'def_sacks');o.append([s['player_display_name'],f"{i(v)} sack{'' if v==1 else 's'}"])
  return o
TV={'2026_16_WAS_MIN':'NFL Network'}
games=[]
for x in sorted((x for x in G if ME in(x['home_team'],x['away_team'])),key=lambda x:x['gameday']):
  home=x['home_team']==ME;o=x['away_team'] if home else x['home_team'];done=x['home_score']!=''
  k=D.datetime.fromisoformat(f"{x['gameday']}T{x['gametime'] or '13:00'}").replace(tzinfo=ZoneInfo('America/New_York'))
  g=dict(id=x['game_id'],wk=int(x['week']),type=x['game_type'],kick=k.isoformat(),tbd=not x['gametime'],opp=o,name=full(o),nick=nick(o),home=home,neutral=x['location']=='Neutral',where=x['stadium'],div=x['div_game']=='1',tv=TV.get(x['game_id'],''))
  g['orec']=rec(log[o])
  if done:g.update(us=int(x['home_score' if home else 'away_score']),them=int(x['away_score' if home else 'home_score']),ot=x['overtime']=='1',lead=leaders(x['game_id']))
  elif x['spread_line']:s=float(x['spread_line'])*(1 if home else -1);g['line']=f"Vikings favored by {s:g}" if s>0 else f"{nick(o)} favored by {-s:g}" if s<0 else 'Even odds'
  games.append(g)
A=C.defaultdict(lambda:C.Counter());P={}
for x in W:
  if x['season_type']!='REG':continue
  k=x['player_display_name'];P[k]=x['position']
  for c in 'completions attempts passing_yards passing_tds passing_interceptions carries rushing_yards rushing_tds receptions targets receiving_yards receiving_tds def_sacks def_interceptions'.split():A[k][c]+=n(x,c)
  A[k]['tkl']+=tkl(x)
def top(c,fn,m=5):return [dict(name=k,pos=P[k],v=i(v[c]),d=fn(v)) for k,v in sorted(A.items(),key=lambda t:-t[1][c])[:m] if v[c]>0]
I=lambda v,c:i(v[c])
lead_=[['Passing yards',top('passing_yards',lambda v:f"{I(v,'passing_tds')} TD, {I(v,'passing_interceptions')} INT",3)],
['Rushing yards',top('rushing_yards',lambda v:f"{I(v,'carries')} carries, {I(v,'rushing_tds')} TD",3)],
['Receiving yards',top('receiving_yards',lambda v:f"{I(v,'receptions')} catches, {I(v,'receiving_tds')} TD",3)],
['Tackles',top('tkl',lambda v:'solo and assisted',3)],['Sacks',top('def_sacks',lambda v:f"{I(v,'tkl')} tackles",3)],
['Interceptions',top('def_interceptions',lambda v:f"{I(v,'tkl')} tackles",3)]]
T={x['team']:x for x in R('team.csv')}
def rank(label,f,hi=True):
  v={t:f(t) for t in teams};return dict(l=label,v=round(v[ME],1),r=1+sum((x>v[ME]) if hi else (x<v[ME]) for x in v.values()))
gp=lambda t:max(1,n(T[t],'games'))
ranks=[rank('Points scored a game',lambda t:sum(r[2] for r in log[t])/len(log[t])),rank('Points allowed a game',lambda t:sum(r[3] for r in log[t])/len(log[t]),False),
rank('Passing yards a game',lambda t:n(T[t],'passing_yards')/gp(t)),rank('Rushing yards a game',lambda t:n(T[t],'rushing_yards')/gp(t)),rank('Sacks',lambda t:n(T[t],'def_sacks')),rank('Interceptions',lambda t:n(T[t],'def_interceptions'))]
ST={'ACT':'Active','RES':'Reserve','DEV':'Practice squad'}
ros=[dict(no=x['jersey_number'],name=x['full_name'],pos=x['depth_chart_position'] or x['position'],st=ST[x['status']],ht=x['height'],wt=x['weight'],born=x['birth_date'],col=x['college'],exp=x['years_exp']) for x in R('roster.csv') if x['team']==ME and x['status'] in ST]
ros.sort(key=lambda x:(list(ST.values()).index(x['st']),int(x['no'] or 999)))
J=[x for x in R('inj.csv') if x['team']==ME];wk=max((int(x['week']) for x in J),default=0)
PR={'Did':'Did not practice','Lim':'Limited in practice','Ful':'Full practice'}
inj=[dict(name=x['full_name'],pos=x['position'],inj=x['report_primary_injury'] or x['practice_primary_injury'],st=x['report_status'],pr=PR.get(x['practice_status'][:3],'')) for x in J if int(x['week'])==wk]
inj.sort(key=lambda x:(['Out','Doubtful','Questionable',''].index(x['st']) if x['st'] in('Out','Doubtful','Questionable','') else 3,list(PR.values()).index(x['pr']) if x['pr'] else 9))
Z=zipfile.ZipFile('cache/f1.zip');F=lambda f:list(csv.DictReader(io.TextIOWrapper(Z.open(f'f1db-{f}.csv'),'utf-8')))
races=F('races');res=F('races-race-results');dn={x['id']:x['name'] for x in F('drivers')};cn={x['id']:x['name'] for x in F('constructors')};gn={x['id']:x['fullName'] for x in F('grands-prix')}
Y=max(x['year'] for x in F('seasons-driver-standings'))
win={x['raceId']:x for x in res if x['year']==Y and x['positionNumber']=='1'}
ds=[x for x in F('seasons-driver-standings') if x['year']==Y];wins=C.Counter(x['driverId'] for x in win.values());cw=C.Counter(x['constructorId'] for x in win.values());team={}
for x in res:
  if x['year']==Y:team[x['driverId']]=cn[x['constructorId']]
f1=dict(year=int(Y),drivers=[dict(name=dn[x['driverId']],team=team.get(x['driverId'],''),pts=i(float(x['points'])),wins=wins[x['driverId']],champ=x['championshipWon']=='true') for x in ds],
teams=[dict(name=cn[x['constructorId']],pts=i(float(x['points'])),wins=cw[x['constructorId']],champ=x['championshipWon']=='true') for x in F('seasons-constructor-standings') if x['year']==Y],
races=[dict(r=int(x['round']),name=gn[x['grandPrixId']],date=x['date'],win=dn[win[x['id']]['driverId']] if x['id'] in win else '',team=cn[win[x['id']]['constructorId']] if x['id'] in win else '') for x in races if x['year']==Y])
NEWS=json.load(open('news.json'));up=[x for x in races if x['date']>=D.date.today().isoformat() and x['id'] not in win]
if up:x=min(up,key=lambda x:x['date']);NEWS['f1next']=dict(name=gn[x['grandPrixId']],date=x['date'],note='Round '+x['round']+' of the season.')
out=dict(built=D.datetime.now(D.timezone.utc).isoformat(timespec='minutes'),season=int(S),rec=rec(log[ME]),seed=seeds.index(ME)+1,games=games,north=[row(t) for t in dv['NFC North']],nfc=[row(t) for t in seeds],leaders=lead_,ranks=ranks,roster=ros,injWeek=wk,injuries=inj,f1=f1,news=NEWS)
json.dump(out,open('site/data.json','w'),ensure_ascii=False,indent=0)
print(out['rec'],'seed',out['seed'],seeds[:9]);print(ranks,f1['drivers'][0],cw,f1['races'][-1],[ (a,b[0]) for a,b in lead_]);print(inj,len(ros),games[-3],games[0])
