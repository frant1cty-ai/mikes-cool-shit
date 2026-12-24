"""Refreshes news.json from public RSS feeds. A feed that fails is skipped; if all fail, the old headlines stay."""
import json,re,html,sys,datetime as D,urllib.request,xml.etree.ElementTree as E
from email.utils import parsedate_to_datetime
FEEDS={'vikings':[('Vikings.com','https://www.vikings.com/rss/news'),('Daily Norseman','https://www.dailynorseman.com/rss/index.xml')],
'f1':[('BBC Sport','https://feeds.bbci.co.uk/sport/formula1/rss.xml'),('RaceFans','https://www.racefans.net/feed/'),('The Race','https://www.the-race.com/rss/'),('Motorsport.com','https://www.motorsport.com/rss/f1/news/')]}
# Mixed feeds: keep only links on the F1 part of the site
ONLY={'BBC Sport':'/sport/formula1/','The Race':'/formula-1/','Motorsport.com':'/f1/'}
def clean(s,m):
  s=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',html.unescape(s or '')))).strip()
  return s if len(s)<=m else s[:m].rsplit(' ',1)[0].rstrip(',.;:')+'…'
def parse(raw,name):
  out=[]
  for x in E.fromstring(raw).iter():
    if x.tag.split('}')[-1] not in('item','entry'):continue
    v={}
    for c in x:
      k=c.tag.split('}')[-1]
      v.setdefault(k,c.get('href') if k=='link' and c.get('href') else c.text or '')
    d=v.get('pubDate') or v.get('published') or v.get('updated') or ''
    try:w=parsedate_to_datetime(d) if ',' in d else D.datetime.fromisoformat(d.replace('Z','+00:00'))
    except ValueError:continue
    if w.tzinfo is None:w=w.replace(tzinfo=D.timezone.utc)
    u=(v.get('link') or '').strip().split('?')[0].replace('http://','https://')
    if u.startswith('https://') and v.get('title') and ONLY.get(name,'') in u:out.append((w,dict(t=re.sub(r' \| (Formula 1|Brief)$','',clean(v['title'],120)),s=re.sub(r'^(Formula 1|Brief) \| ','',clean(v.get('description') or v.get('summary'),170)),o=name,d=w.date().isoformat(),u=u)))
  return sorted(out,key=lambda t:t[0],reverse=True)
def main():
  N=json.load(open('news.json'));got=False;now=D.datetime.now(D.timezone.utc)
  for sec,fs in FEEDS.items():
    al=[]
    for name,u in fs:
      try:
        r=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (compatible; rss-reader)'})
        a=parse(urllib.request.urlopen(r,timeout=25).read(),name);al+=a[:4 if sec=='f1' else 6];print('ok',name,len(a))
      except Exception as x:print('skipped',name,x)
    al=[a for a in al if now-a[0]<D.timedelta(days=30)]
    if al:N[sec]=[a[1] for a in sorted(al,key=lambda t:t[0],reverse=True)[:7 if sec=='f1' else 6]];got=True
  if got:N['checked']=now.date().isoformat();json.dump(N,open('news.json','w'),ensure_ascii=False,indent=1)
if __name__=='__main__':main()
