"""Resolve organisation logos from the published registry shipped in data/.

The research pipeline that found, downloaded and checked these logos stays in
development/scripts/organisation_logos.py; this is its runtime lookup only.
"""
import collections,gzip,json,re,unicodedata
from pathlib import Path

def normal(text):return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKD',text).casefold(),re.UNICODE))
def rows(path):
    with gzip.open(path,'rt') as f:
        for line in f:yield json.loads(line)

class LogoRegistry:
    """Resolve exact source IDs first; ambiguous name/country aliases fail closed."""
    def __init__(self,path):
        self.records={};self.aliases=collections.defaultdict(set)
        if not Path(path).exists():return
        for e in rows(path):
            self.records[e['id']]=e
            for n in e['names']:self.aliases[(normal(n),e['country'])].add(e['id'])
    def lookup(self,source_id=None,name='',country=''):
        if source_id:
            e=self.records.get(source_id)
            if e is None:return {}
        else:
            keys=self.aliases.get((normal(name),country),set());found=[self.records[k] for k in keys]
            choices=[r['selected'] for r in found if r.get('selected')]
            if len(choices)!=len(found) or not choices or len({a['sha256'] for a in choices})!=1:return {}
            e=found[0]
        a=e.get('selected')
        if not a or not a.get('display_eligible'):return {}
        file=a.get('file','')
        if not re.fullmatch(r'web/assets/organisations/[a-f0-9]{32}\.(png|jpg|gif|webp|ico|svg)',file):return {}
        return {'logo_url':'/'+file.removeprefix('web/'),'logo_kind':a['kind'],'logo_source_url':a['page_url'],'logo_verification':a['verification'],'logo_background':a.get('background','light')}

