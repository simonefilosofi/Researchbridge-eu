"""Explicit expanded profile, restoring frozen V4 module settings after each operation."""
from contextlib import contextmanager,ExitStack,closing
import copy
import hashlib
import json
import re
from pathlib import Path
import sqlite3
import threading
from unittest.mock import patch
try:
    from . import evidence_qualification,source_selection,coordinator,scientific_agent,single_agent,industry_agent,industry_knowledge,verify_proposal,coverage_messages,rag_pilot,openai_client
except ImportError:
    import evidence_qualification,source_selection,coordinator,scientific_agent,single_agent,industry_agent,industry_knowledge,verify_proposal,coverage_messages,rag_pilot,openai_client
ROOT=Path(__file__).resolve().parent.parent
SECTORS=('heat_pumps','forest_inventory','organisational_innovation','entrepreneurship_technology_transfer','public_policy_social_impact','other')
LOCK=threading.RLock()
ACADEMIC=scientific_agent.AcademicTools
ROUTE=coordinator.route_request
INDUSTRY=industry_knowledge.IndustryKnowledge
DATA=ROOT/'data/expanded/industry_evidence.json'
CACHE=ROOT/'runtime/expanded/industry_embeddings.json'


def route_request(request,task=None,model=None):
    """Preserve an explicit research statement even for industry-only intake."""
    match=re.match(r'(?is)^i study\s+(.+?)(?:\.(?=\s|$)|$)',request.strip()) if isinstance(request,str) else None
    literal=match.group(1).strip() if match and task is None else None
    answer=ROUTE(request,task=task or literal,model=model)
    if literal:answer['task_origin']='expanded_explicit_statement'
    return answer


def paths():
    selection=json.loads((ROOT/'data/expanded/strategy_selection.json').read_text())
    representation=selection['selected_representation']
    filenames={'full_abstract':'full_abstract.db','sliding_window':'rag_pilot_engage.db'}
    if representation not in filenames:raise ValueError('Unknown selected representation.')
    return ROOT/'runtime/expanded'/filenames[representation],ROOT/'runtime/expanded/rag_embeddings.db',representation


class ExpandedAcademicTools(ACADEMIC):
    def __init__(self,mode='pilot_semantic',**kwargs):
        db,cache,_=paths()
        super().__init__(mode,pilot=db,cache=cache,**kwargs)
        rows,_,_=rag_pilot.passages(db)
        self.coverage=f'Expanded curated corpus: {len({r["project_id"] for r in rows})} projects, {len(rows)} indexed text units; source dates and collaboration availability require checking.'

    def search_knowledge(self,query,timeout=90):
        result=super().search_knowledge(query,timeout)
        if self.mode=='pilot_semantic':result.update(coverage=self.coverage,mode='expanded_semantic')
        return result


class ExpandedIndustryKnowledge(INDUSTRY):
    def __init__(self,path=DATA,cache=CACHE,method='semantic'):
        if method not in ('semantic','bm25'):raise ValueError('Unknown industry retrieval method.')
        self.data=json.loads(Path(path).read_text());self.records={r['id']:r for r in self.data['records']}
        self.cache=Path(cache);self.method=method;self.known=set();self.read={}
        if len(self.records)!=len(self.data['records']):raise ValueError('Duplicate expanded industry IDs.')
        source_ids={s['id'] for s in self.data['sources']}
        for record in self.records.values():
            if record['entity_type'] not in industry_knowledge.TYPES or record['sector'] not in SECTORS[:-1]:raise ValueError('Unregistered expanded evidence type/sector.')
            if record['source_id'] not in source_ids or record['european_scope'] not in ('EU','DE','GB','FI'):raise ValueError('Missing source or European-scope annotation.')
            if hashlib.sha256(record['text'].encode()).hexdigest()!=record['content_sha256']:raise ValueError('Expanded evidence content changed.')


def check_ready():
    db,cache,representation=paths();rows,fingerprint,_=rag_pilot.passages(db)
    selection=json.loads((ROOT/'data/expanded/strategy_selection.json').read_text())
    if selection['layout_fingerprints'][representation]!=fingerprint:raise ValueError('Selected academic corpus changed.')
    model=openai_client.load_environment()['embedding_model']
    with closing(sqlite3.connect(cache.resolve().as_uri()+'?mode=ro',uri=True)) as conn:
        for row in rows:
            item=conn.execute('SELECT dimensions FROM embeddings WHERE model=? AND content_hash=?',(model,rag_pilot.content_key(rag_pilot.document_text(row)))).fetchone()
            if item is None or item[0]!=1536:raise ValueError('Expanded academic embedding index incomplete or model/dimension mismatch.')
    knowledge=ExpandedIndustryKnowledge();industry_cache=json.loads(CACHE.read_text())
    if industry_cache['model']!=model:raise ValueError('Expanded industry/query embedding model differs.')
    for record in knowledge.records.values():
        key=hashlib.sha256(knowledge.input_text(record).encode()).hexdigest()
        vector=industry_cache['vectors'].get(key)
        if vector is None or len(openai_client.normalise(vector))!=1536:raise ValueError('Expanded industry embedding index incomplete.')
    return {'profile':'expanded','representation':representation,'projects':len({r['project_id'] for r in rows}),'text_units':len(rows),
        'industry_sectors':list(SECTORS[:-1]),'industry_notes':len(knowledge.records),'query_adapter_enabled':False}


@contextmanager
def activate(profile='baseline'):
    """All app worker/API callers share a lock so profile globals cannot overlap."""
    if profile not in ('baseline','expanded'):raise ValueError('Choose baseline or expanded profile.')
    with LOCK:
        if profile=='baseline':
            yield;return
        plan=copy.deepcopy(industry_agent.PLAN);plan['properties']['sector']['enum']=list(SECTORS)
        plan['properties']['query']['maxLength']=250
        plan['properties']['reason'].update(maxLength=160,pattern=r'^[^\r\n\t]*$')
        single=copy.deepcopy(single_agent.PLAN);single['properties']['sector']['enum']=list(SECTORS)
        final=copy.deepcopy(industry_agent.FINAL)
        fields=final['properties']['opportunities']['items']['properties']
        fields['validation_questions'].update(minItems=3,maxItems=4)
        fields['validation_questions']['items'].update(maxLength=240,pattern=r'^[^\r\n\t]*$')
        fields['unknowns'].update(minItems=1,maxItems=4)
        fields['unknowns']['items'].update(maxLength=220,pattern=r'^[^\r\n\t]*$')
        concise='Return 3-4 short single-line validation questions, each at most 240 characters, and at most 4 short unknowns. Keep JSON syntax out of prose values.'
        search=copy.deepcopy(verify_proposal.SEARCH_DECISION);search['properties']['sector']['enum']=list(SECTORS)
        verifier=copy.deepcopy(verify_proposal.PLAN);verifier['properties']['decision']['anyOf'][1]=search
        prompt='Covered sector IDs: '+', '.join(SECTORS[:-1])+'. organisational_innovation is limited to hybrid teams and HR workflows; entrepreneurship_technology_transfer to research commercialisation and co-creation; public_policy_social_impact to science-policy brokerage. Use other outside retained evidence; never force a broad sector match.'
        messages=copy.deepcopy(coverage_messages.MESSAGES)
        messages['industry']['explanation']='No supported application can be published from evidence read in this run. This five-theme curated profile has narrow topic coverage; a gap is not absence of a real market need.'
        with ExitStack() as stack:
            for module in (scientific_agent,industry_agent,single_agent):
                stack.enter_context(patch.object(module,"structured_response",evidence_qualification.generation_response(source_selection.guarded_response(module.structured_response))))
            for module in (scientific_agent,single_agent):
                stack.enter_context(patch.object(module,'FINDINGS_SCHEMA',evidence_qualification.academic_schema(module.FINDINGS_SCHEMA)))
                stack.enter_context(patch.object(module,'FINDINGS_PROMPT',module.FINDINGS_PROMPT+'\n'+evidence_qualification.ATTRIBUTE_PROMPT))
                stack.enter_context(patch.object(module,'attach_proposals',evidence_qualification.attach_proposals(module.attach_proposals)))
            stack.enter_context(patch.object(verify_proposal,'structured_response',evidence_qualification.verification_response(verify_proposal.structured_response)))
            stack.enter_context(patch.object(verify_proposal,'FINAL_PROMPT',verify_proposal.FINAL_PROMPT+'\n'+evidence_qualification.VERIFY_PROMPT))
            for module in (coordinator,single_agent):stack.enter_context(patch.object(module,'route_request',route_request))
            for module in (coordinator,scientific_agent,single_agent):stack.enter_context(patch.object(module,'AcademicTools',ExpandedAcademicTools))
            for module in (coordinator,industry_agent,single_agent,verify_proposal):stack.enter_context(patch.object(module,'IndustryKnowledge',ExpandedIndustryKnowledge))
            for module in (industry_knowledge,industry_agent):stack.enter_context(patch.object(module,'SECTORS',SECTORS))
            for module,name,value in [(industry_agent,'PLAN',plan),(industry_agent,'PLAN_PROMPT',industry_agent.PLAN_PROMPT.replace('Covered sectors are heat_pumps and forest_inventory. Use other for unrelated topics; never force a match.',prompt)),
                (industry_agent,'FINAL',final),(industry_agent,'FINAL_PROMPT',industry_agent.FINAL_PROMPT+'\n'+concise),
                (single_agent,'INDUSTRY_SCHEMA',final),(single_agent,'INDUSTRY_PROMPT',single_agent.INDUSTRY_PROMPT+'\n'+concise),
                (single_agent,'PLAN',single),(single_agent,'PLAN_PROMPT',single_agent.PLAN_PROMPT.replace('Industry sectors are heat_pumps and forest_inventory; use other for unrelated tasks and admit the coverage gap.',prompt)),
                (verify_proposal,'SEARCH_DECISION',search),(verify_proposal,'PLAN',verifier),(coverage_messages,'MESSAGES',messages)]:
                stack.enter_context(patch.object(module,name,value))
            yield
