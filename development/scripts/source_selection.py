"""Bind expanded planner choices to IDs returned by this run's searches."""
import copy
import json

READS={'read_source','read_academic','read_industry'}


def constrain(messages,schema):
    fields=schema.get('properties',{})
    actions=fields.get('action',{}).get('enum',[])
    if not READS.intersection(actions):return schema,None
    payload=json.loads(messages[-1]['content'])
    academic=set();industry=set()
    for observation in payload.get('observations',[]):
        action=observation.get('action');result=observation.get('result',{})
        if action not in ('search_knowledge','search_academic','search_industry') or not isinstance(result,dict):continue
        for hit in result.get('results',[]):
            if action!='search_industry' and isinstance(hit.get('project_id'),str):academic.add(hit['project_id'])
            if action!='search_academic' and isinstance(hit.get('id'),str) and hit.get('entity_type') in ('industry_problem','existing_solution','adoption_constraint','organisation'):industry.add(hit['id'])
    bounded=copy.deepcopy(schema);props=bounded['properties']
    if 'project_id' in props:props['project_id']['enum']=['']+sorted(academic)
    if 'source_ids' in props:
        props['source_ids']['items']['enum']=sorted(industry) or ['']
        if not industry:props['source_ids']['maxItems']=0
    allowed=list(actions)
    for action in list(allowed):
        if action=='read_academic' and not academic or action=='read_industry' and not industry or action=='read_source' and not (academic if 'project_id' in props else industry):allowed.remove(action)
    props['action']['enum']=allowed
    return bounded,{'academic':academic,'industry':industry}


def guarded_response(delegate):
    def call(messages,schema,model,max_output_tokens=1800,timeout=90):
        bounded,known=constrain(messages,schema)
        answer,usage,resolved=delegate(messages,bounded,model,max_output_tokens,timeout=timeout)
        if known is not None:
            action=answer.get('action')
            if action not in bounded['properties']['action']['enum']:raise ValueError('Planner chose an unavailable source action.')
            if action=='read_academic' or action=='read_source' and 'project_id' in bounded['properties']:
                if answer.get('project_id') not in known['academic']:raise ValueError('Planner project ID was not returned by this run search.')
            if action=='read_industry' or action=='read_source' and 'source_ids' in bounded['properties']:
                ids=answer.get('source_ids')
                if not isinstance(ids,list) or not 1<=len(ids)<=4 or len(set(ids))!=len(ids) or any(i not in known['industry'] for i in ids):raise ValueError('Planner evidence IDs must be distinct IDs returned by this run search.')
        return answer,usage,resolved
    return call
