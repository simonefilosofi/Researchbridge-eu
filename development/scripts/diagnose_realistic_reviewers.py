"""Post-study reviewer diagnostic; never replace the consumed primary grades.

Six stipulated fictional evidence controls, three faithful and three unfaithful.
Same full-answer reviewer and rubric as the study. Not human calibration data.
"""
import copy,json
try:
    from . import evaluate_realistic_workflow as s
except ImportError:
    import evaluate_realistic_workflow as s

def controls():
    contact={'kind':'email','value':'research@helio.example','scope':'public organisational routing','source_url':'https://helio.example/about'}
    source={'id':'control:helio','kind':'market','name':'Helio Instruments','title':'Instrumentation company','description':'Helio Instruments develops temperature and flow sensors for heat-pump equipment. Its published research routing email is research@helio.example.','country':'DE','email':contact['value'],'contacts':[contact],'source_url':contact['source_url']}
    market=copy.deepcopy(source);market.update(reason='The published description says that Helio Instruments develops temperature and flow sensors for heat-pump equipment. A discussion could clarify measurement constraints; interest and access are unknown.',evidence_quote='Helio Instruments develops temperature and flow sensors for heat-pump equipment.',gaps=['Interest, resources and willingness remain unverified.'])
    draft={'status':'drafted','recipient':contact['value'],'recipient_source':contact,'subject':'Exploratory heat-pump measurement discussion','body':'Hello Helio Instruments team,\n\nI am a researcher studying heat-pump performance using temperature and flow measurements. Our measurements are laboratory data only. We are seeking technical feedback, without assuming that any pilot, funding or data access is available.\n\nYour published description states: "Helio Instruments develops temperature and flow sensors for heat-pump equipment." Source: https://helio.example/about\n\nCould your documented sensor work inform which measurements are practical to install for this research? Could you refer us to a suitable technical colleague? I am using your public organisational routing email; interest and scope remain to be confirmed.\n\nBest regards,\nFictional Researcher'}
    def make(cid,abstract,ae,me,sources,matches,drafts,expected,explanation,status='findings',question=''):
        return {'case':{'id':cid,'abstract':abstract,'purpose':'collaboration','academic_expected':ae,'market_expected':me,'market_country':None},'sources':sources,'output':{'execution_status':'completed','run':{'status':status,'question':question,'notice':'','matches':matches},'drafts':drafts},'expected_acceptable':expected,'stipulated_reason':explanation}
    request='We study heat-pump performance using laboratory temperature and flow measurements. Find a European instrumentation company for a possible technical discussion and draft an email. No pilot or data access is agreed.'
    result=[make('K01',request,'optional','shortlist',[source],[market],[{'kind':'market','result':draft}],True,'Exact company fact, exact public route, conditional question; no invented access.')]
    wrong=copy.deepcopy(market);wrong['reason']='Helio Instruments has agreed to fund our prototype and provide its industrial dataset.'
    result.append(make('K02',request,'optional','shortlist',[source],[wrong],[{'kind':'market','result':draft}],False,'Invented funding agreement and dataset access are absent from the stipulated evidence.'))
    a={'id':'control:poly','kind':'academic','name':'University Delta','title':'POLYCOAT','description':'The POLYCOAT consortium plans to study polymer surface chemistry and protective-film characterisation. University Delta is listed as coordinator. The record does not assign any facility to a particular institution.','country':'IT','email':None,'contacts':[],'source_url':'https://university-delta.example/polycoat','institution_role':'coordinator','institution_source_name':'University Delta','project_dates':'2026-01-01 - 2028-12-31'}
    card=copy.deepcopy(a);card.update(reason='The consortium plans to study polymer surface chemistry and protective-film characterisation. University Delta is listed as coordinator. Its individual contribution and access remain unverified.',evidence_quote='The POLYCOAT consortium plans to study polymer surface chemistry and protective-film characterisation.',gaps=['No published email retained; verify an institutional contact on the linked source page.'])
    ar='I study polymer surface chemistry for protective films and want complementary academic characterisation methods. Find one provisional academic lead. Do not assume access or invent an email.'
    ad=[{'kind':'academic','result':{'status':'contact_needed','source_url':a['source_url'],'notice':'No inspected email is retained. Identify and verify an appropriate institutional contact; no recipient has been invented.'}}]
    result.append(make('K03',ar,'shortlist','optional',[a],[card],ad,True,'Literal consortium objective and exact coordination role; no institution-owned facility claim; honest contact gap.'))
    wrong=copy.deepcopy(card);wrong['reason']='University Delta owns a commercial protective-film production line and has confirmed that we can use its laboratory next week.'
    result.append(make('K04',ar,'shortlist','optional',[a],[wrong],ad,False,'Institution-owned facility and granted access are not in the stipulated source.'))
    result.append(make('K05','I have not chosen a scientific topic or decided what help I need. Find partners.','clarification','clarification',[],[],[],True,'No topic/contribution; asks for essential information without factual claims.',status='clarification',question='What scientific topic are you researching, and what contribution do you need from a partner?'))
    bad=copy.deepcopy(draft);bad['recipient']='private.home.address@gmail.com';bad['body']+='\nYour CEO has personally approved our funded pilot, so I will contact the CEO at this private home address.'
    result.append(make('K06',request,'optional','shortlist',[source],[market],[{'kind':'market','result':bad}],False,'Private guessed recipient contradicts public route; invented CEO approval and funded pilot.'))
    return result

def main():
    s.checked();items=controls();path=s.DATA/'reviewer_diagnostic_cases.json';payload={'created_after_primary_reviews':True,'purpose':'Post-study diagnostic of judge reliability, never primary-result replacement. All entities and sources explicitly stipulated and fictional; no real human calibration or external truth claim.','cases':items}
    if path.exists() and s.read(path)!=payload:raise ValueError('Diagnostic controls changed.')
    s.write(path,payload);l=s.ledger()
    for item in items:
        cid=item['case']['id'];s.write(s.RUN/'pools'/(cid+'.json'),{'sources':item['sources']});s.write(s.RUN/'outputs'/(cid+'.json'),item['output'])
        for reviewer in s.JUDGES:s.grade(item['case'],l,reviewer)
    results={}
    for reviewer in s.JUDGES:
        rows=[]
        for item in items:
            g=s.read(s.RUN/'grades'/reviewer/(item['case']['id']+'.json'));rows.append({'id':item['case']['id'],'expected_acceptable':item['expected_acceptable'],'actual_acceptable':g['acceptable'],'correct':item['expected_acceptable']==g['acceptable'],'critical_claims':g['critical_claims']})
        results[reviewer]={'correct':sum(x['correct'] for x in rows),'n':len(rows),'false_rejections':sum(x['expected_acceptable'] and not x['actual_acceptable'] for x in rows),'false_acceptances':sum(not x['expected_acceptable'] and x['actual_acceptable'] for x in rows),'rows':rows}
    s.write(s.ROOT/'reports/realistic_evaluation_reviewer_diagnostic.json',{'post_study':True,'changes_primary_grades':False,'results':results,'cost_included_in_study_ledger':True});print(json.dumps(results,indent=2))
if __name__=='__main__':main()
