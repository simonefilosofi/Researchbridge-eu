"""Convert named-search leads into bounded, explicitly unverified website jobs."""
import argparse,hashlib,json,re,sys,unicodedata
from collections import defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
try:
    from .collect_market_web_evidence import job,public_url
except ImportError:
    from collect_market_web_evidence import job,public_url
STOP=set('the and for of de di da del la le les des et und der die das gmbh mbh ag sa sas srl spa sl slu sro ltd limited plc bv as oy ab sarl se services service research international technologies technology solutions consulting consult group european europe centre center institute university business industrial engineering innovation operations energy development'.split())
EXCLUDE=re.compile(r'linkedin|facebook|twitter|instagram|youtube|wikipedia|crunchbase|zoominfo|signalhire|rocketreach|contactout|pitchbook|dnb\.com|northdata|societe\.com|pappers|kompass|verif\.|iberinform|einforma|companyinfo|companyhouse|companieshouse|gov\.|gouv\.|europa\.eu|researchgate|cordis|keep\.eu|cordis|researchranking|cbe\.ju|euresearch|find-and-update|companywall|emis\.com|terrapinn|bloomberg|opencorporates|eu-startups|zefix|moneyhouse|fundingbox|openalex',re.I)
def tokens(text):return [t for t in re.findall(r'[a-z0-9]{3,}',unicodedata.normalize('NFKD',text).encode('ascii','ignore').decode().lower()) if t not in STOP]
def plan(root,old_jobs):
 rows=[r for p in sorted((Path(root)/'discovery').glob('search_*.json')) for r in json.loads(p.read_text())]
 candidates={};source_refs=defaultdict(list)
 for row in rows:
  if not row['results']:continue
  mid=row['market_id'];ts=tokens(row['name']);scored=[]
  for hit in row['results']:
   url=public_url(hit['url'])
   if not url:continue
   from urllib.parse import urlsplit,urlunsplit
   p=urlsplit(url);host=p.hostname or ''
   if EXCLUDE.search(host) or re.search(r'\.(pdf|docx?|xlsx?|zip|png|jpg)(\?|$)',url,re.I):continue
   ht=[t for t in ts if t in host.lower()];tt=[t for t in ts if t in hit['title'].lower()]
   # Require an organisation-name token in the host. This is only a lead, not verification.
   if not ht:continue
   score=sum(min(len(t),15) for t in ht)*3+len(tt)
   if re.search(r'project|consortium|partners|directory|catalogue|exhibitor|supplier',hit['title']+' '+host,re.I):score-=15
   if score>0:scored.append((score,url,hit))
  for score,url,hit in sorted(scored,key=lambda x:(x[0],x[1]),reverse=True)[:2]:
   item=candidates.setdefault(url,job(url,'named_search_site_identity_pending',[]));item['market_ids']=sorted(set(item['market_ids']+[mid]));source_refs[url].append({'market_id':mid,'query':row['query'],'searched_at':row['attempted_at'],'result_title':hit['title'],'association_score':score})
 existing={j['url']:j for j in json.loads(Path(old_jobs).read_text())}
 for url,item in candidates.items():item['discovery_refs']=source_refs[url];item['already_downloaded_in_prior_pass']=url in existing
 return list(candidates.values())
def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--old-jobs',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();jobs=plan(a.root,a.old_jobs);a.output.write_text(json.dumps(jobs,indent=2,ensure_ascii=False)+'\n');print(json.dumps({'jobs':len(jobs),'candidates':len({m for j in jobs for m in j['market_ids']}),'already_downloaded':sum(j['already_downloaded_in_prior_pass'] for j in jobs)}))
if __name__=='__main__':main()
