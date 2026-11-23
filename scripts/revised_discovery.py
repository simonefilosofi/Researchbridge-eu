"""Separated scientific/market intents, verified literal evidence and reviewed drafts."""
import json,re
from urllib.parse import urlsplit
try:
    from .application_store import validate_message
except ImportError:
    from application_store import validate_message
try:
    from . import guided_discovery as base,academic_matching as academic,guided_market as market,discovery_portal as legacy,openai_client as api
except ImportError:
    import guided_discovery as base,academic_matching as academic,guided_market as market,discovery_portal as legacy,openai_client as api
CONTACT_POLICIES=('research_leads','outreach_ready')
DEFAULT_CONTACT_POLICY='research_leads'

def has_published_email(card):
    """Require a valid retained email and its exact published source binding."""
    email=card.get('email')
    if not isinstance(email,str):return False
    try:validate_message(email,'Research discussion','Draft')
    except ValueError:return False
    for contact in card.get('contacts',[]):
        if contact.get('kind')!='email' or contact.get('value')!=email:continue
        try:source=urlsplit(contact.get('source_url',''))
        except (TypeError,ValueError):continue
        if source.scheme in ('https','http') and source.hostname:return True
    return False

class RevisedDiscoveryPortal(base.GuidedDiscoveryPortal):
    def prepare(self,data):
        abstract=legacy.text(data.get('abstract',''),24000,'Research abstract');purpose=data.get('purpose','validation');mode=data.get('mode','live')
        if purpose not in ('validation','collaboration','funding') or mode not in ('live','local'):raise ValueError('Unsupported discovery mode or purpose.')
        if mode=='live' and not api.load_environment()['key_configured']:raise ValueError('AI matching is not configured. Use local source search.')
        contact_policy=data.get('contact_policy',DEFAULT_CONTACT_POLICY)
        if contact_policy not in CONTACT_POLICIES:raise ValueError('Unsupported academic contact policy.')
        intent=academic.plan(abstract,purpose,mode=='live');candidates=[] if intent['clarify'] else market.search(intent,self.root,hybrid=mode=='live',limit=12)
        return {'abstract':abstract,'purpose':purpose,'mode':mode,'intent':intent,'candidates':candidates,'contact_policy':contact_policy}
    def academic_cards(self,prepared,assess=True):
        config=self.root/'data/workflow_repair/selected_configuration.json'
        selected=json.loads(config.read_text()) if config.exists() else {'retrieval_method':'hybrid','academic_model':academic.MODEL}
        result=academic.retrieve(prepared['intent'],self.root,selected['retrieval_method'] if prepared['mode']=='live' else 'bm25')
        cards=super().academic_cards(prepared,assess=False,retrieved=result,deduplicate=False)
        if assess:
            policy=prepared.get('contact_policy',DEFAULT_CONTACT_POLICY)
            if policy not in CONTACT_POLICIES:raise ValueError('Unsupported academic contact policy.')
            excluded=[c['id'] for c in cards if not has_published_email(c)]
            if policy=='outreach_ready':cards=[c for c in cards if has_published_email(c)]
            self.academic_contact_trace={'policy':policy,'retrieved_candidates':len(cards)+(len(excluded) if policy=='outreach_ready' else 0),'eligible_candidates':len(cards),'excluded_without_published_email':excluded if policy=='outreach_ready' else []}
        if prepared['mode']=='live' and assess:
            cards,trace=academic.assess(prepared['intent']['academic_need'],cards,selected['academic_model']);self.academic_trace=trace
        return cards[:1] if assess else cards
    def finish(self,*args,**kwargs):
        self.academic_trace={};self.academic_contact_trace={}
        result=super().finish(*args,**kwargs);result['academic_method']='Scientific-intent retrieval with literal objective evidence and participation-role checks';result['academic_trace']=getattr(self,'academic_trace',{})
        prepared=args[0] if args else kwargs.get('prepared',{})
        result['contact_policy']=prepared.get('contact_policy',DEFAULT_CONTACT_POLICY);result['academic_contact_filter']=getattr(self,'academic_contact_trace',{})
        if result.get('component_status',{}).get('academic')=='no_supported_match' and result['contact_policy']=='outreach_ready':
            result['component_status']['academic']='no_supported_contactable_match'
            result['notice']+=' No academic match with both sufficient evidence and a published email was found in the searched pool. Try refining your research need.'
        self._path(result['id']).write_text(json.dumps(result,ensure_ascii=False));return result
    def draft(self,data):
        run=self.load(data.get('discovery_id'));match=next((m for m in run['matches'] if m['id']==data.get('match_id')),None)
        if not match:raise ValueError('Select a match from this discovery first.')
        sender=legacy.text(data.get('sender',''),100,'Your name');institution=legacy.text(data.get('institution',''),160,'Institution',False)
        if any(c in sender+institution for c in '\r\n'):raise ValueError('Use single-line sender details.')
        mode=data.get('mode','model')
        if mode not in ('model','template'):raise ValueError('Unsupported drafting mode.')
        if not match.get('email'):return {'status':'contact_needed','source_url':match['source_url'],'notice':'No inspected email is retained. Identify and review an appropriate institutional route; no recipient has been invented.'}
        quote=match.get('evidence_quote') or match['description']
        if quote not in match['description']:raise ValueError('Draft source quote no longer matches retained evidence.')
        if mode=='model':
            answer,usage,model=api.structured_response([{'role':'system','content':base.DRAFT_PROMPT},{'role':'user','content':json.dumps({'research':run['abstract']},ensure_ascii=False)}],legacy.object_schema({'research_summary':{'type':'string'}}),market.MATCHER,max_output_tokens=650,timeout=60)
            summary=legacy.text(answer['research_summary'],1800,'Research summary')
        else:summary=run['intent']['research_summary'][:1800]
        intro=f'Hello {match["name"]} team,\n\nMy name is {sender}'+(f', from {institution}' if institution else '')+'. I am seeking an exploratory research discussion and practical feedback.\n\n'+summary
        if match['kind']=='academic':
            role=match.get('institution_role','listed participant')
            source=f'I came across the project “{match["title"]}”. Its participation record lists {match["name"]} as {role}. The consortium objective states: "{quote}"\nSource: {match["source_url"]}\n\nThis describes project-level plans. I would like to clarify your institution’s own contribution; I am not assuming that a particular lab owns the methods, data or facilities mentioned.'
            question='Could the work described in this objective inform our research, and which team could clarify your institution’s relevant contribution?'
        else:
            source=f'Your organisation’s published description states: "{quote}"\nSource: {match["source_url"]}\n\nThis prompted me to explore whether the documented activity could be relevant to our research. I am seeking feedback without assuming available facilities, data, funding or an agreed collaboration.'
            question='Could the documented activity quoted above be relevant to our research, and what practical constraints should we consider?'
            if run['purpose']=='funding':question='Does our project fall within your investment or commercialisation remit, including stage and geography, and which technical evidence or milestones would you need before considering it?'
            elif run['purpose']=='validation':question='Based on the research outlined above and your documented activity, which practical problem or workflow should we investigate, and what evidence would you need to assess its usefulness?'
        body=intro+'\n\n'+source+'\n\n'+question+'\n\nWhat information would your team need to assess an initial discussion, or could you refer us to an appropriate colleague?\n\nI am using a published organisational routing address, which may not reach the relevant project team directly. I would appreciate a referral if another colleague is better placed to respond. Interest, scope and any access arrangements would need confirmation.\n\nBest regards,\n'+sender+('\n'+institution if institution else '')
        return {'status':'drafted','recipient':match['email'],'subject':('Research discussion: '+re.sub(r'[\r\n]+',' ',match['title']))[:160],'body':body,'generator':mode,'match_id':match['id'],'recipient_source':next(c for c in match['contacts'] if c['kind']=='email' and c['value']==match['email']),'notice':'Editable draft only. Review this exact recipient and message before opening your email app.'}
