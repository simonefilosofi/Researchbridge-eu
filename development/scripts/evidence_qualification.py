"""Small expanded-profile controls for requested attributes and mixed claims."""
import copy,json
try:
    from .rag_pilot import object_schema,array_schema
    from .research_workflow import source_sentences
except ImportError:
    from rag_pilot import object_schema,array_schema
    from research_workflow import source_sentences

ATTRIBUTE_PROMPT="""Before proposing a lead, compare up to three central attributes requested by the user with the source. Include required attributes from BOTH stated research and wanted contribution (durability, modality, independent data, access, etc.). Return attribute_checks: requested_attribute, source_status, sentence_ids, note. source_stated means explicitly stated work/plans, not delivered capability; not_established means the retained objective does not establish that attribute; contradicted requires an explicitly incompatible source statement. Source-stated and contradicted checks need exact source sentence IDs. Keep the rationale source-only: never import a requested adjective such as durable into the project's description without evidence. A related lead is allowed when an attribute is not established, but state that gap explicitly in the rationale/unknowns. Proposed experiments belong in the joint step, never as existing capabilities."""
VERIFY_PROMPT="""Decompose each claim into 1-3 material_parts before assigning the overall status. Keep qualifiers such as durable, independent, clinical, available, completed and proven as separate material assertions when relevant. For each part give its text, supported/contradicted/unverified status, evidence IDs and a short reason. The user's requested attribute is not source evidence. A mixed claim is supported only if EVERY material part is supported. Any missing material attribute means unverified. Contradicted requires an explicit incompatible statement: silence is not contradiction. Plans do not establish completed results or access. Future proposals are unverified even when reasonable. Do not drop an unsupported adjective when summarising a claim. Keep parts and reasons brief."""


def academic_schema(base):
    schema=copy.deepcopy(base);item=schema['properties']['recommendations']['items']
    check=object_schema({'requested_attribute':{'type':'string','maxLength':160},
        'source_status':{'type':'string','enum':['source_stated','not_established','contradicted']},
        'sentence_ids':array_schema({'type':'string'},2),'note':{'type':'string','maxLength':240}})
    item['properties']['attribute_checks']=array_schema(check,3)
    item['properties']['attribute_checks']['minItems']=1
    item['required'].append('attribute_checks')
    return schema


def generation_response(delegate):
    def call(messages,schema,model,max_output_tokens=1800,timeout=90):
        props=schema.get('properties',{});science=props.get('scientific',schema)
        recs=science.get('properties',{}).get('recommendations')
        if recs and 'attribute_checks' in recs['items']['properties']:
            schema=copy.deepcopy(schema);props=schema['properties'];science=props.get('scientific',schema)
            payload=json.loads(messages[-1]['content']);ids=[sentence['id'] for source in payload.get('sources',[]) for sentence in source.get('sentences',[])]
            field=science['properties']['recommendations']['items']['properties']['attribute_checks']['items']['properties']['sentence_ids']
            field['items']['enum']=ids or ['']
            if not ids:field['maxItems']=0
        return delegate(messages,schema,model,max_output_tokens,timeout=timeout)
    return call


def attach_proposals(delegate):
    def attach(selection,context,profile=None):
        sentences={s['id']:s for s in source_sentences(context)}
        # Validate before the original attachment so invalid extra IDs cannot publish.
        for proposal in selection['recommendations']:
            checks=proposal.get('attribute_checks',[])
            if not 1<=len(checks)<=3:raise ValueError('Check 1-3 central requested attributes.')
            for check in checks:
                status=check['source_status'];ids=check['sentence_ids']
                if status not in ('source_stated','not_established','contradicted') or not check['note'].strip():raise ValueError('Attribute status and limitation are required.')
                if status!='not_established' and not ids:raise ValueError('Attribute assertions need source sentence IDs.')
                if any(i not in sentences or sentences[i]['project_id']!=proposal['project_id'] for i in ids):raise ValueError('Attribute sentence must belong to the selected project.')
        answer=delegate(selection,context,profile)
        for lead,proposal in zip(answer['recommendations'],selection['recommendations']):
            lead['attribute_checks']=copy.deepcopy(proposal['attribute_checks'])
            for check in lead['attribute_checks']:
                if check['source_status']!='source_stated':
                    lead['unknowns'].append('Requested attribute '+check['requested_attribute']+': '+check['source_status'].replace('_',' ')+'. '+check['note'])
        return answer
    return attach


def verification_response(delegate):
    def call(messages,schema,model,max_output_tokens=1800,timeout=90):
        if 'checks' not in schema.get('properties',{}):return delegate(messages,schema,model,max_output_tokens,timeout=timeout)
        schema=copy.deepcopy(schema);items=schema['properties']['checks']['items'];variants=items.get('anyOf',[items])
        for variant in variants:
            ids=variant['properties']['evidence_ids']['items']['enum']
            part=object_schema({'text':{'type':'string','maxLength':180},'status':{'type':'string','enum':['supported','contradicted','unverified']},
                'evidence_ids':array_schema({'type':'string','enum':ids},2),'reason':{'type':'string','maxLength':220}})
            variant['properties']['material_parts']=array_schema(part,3);variant['properties']['material_parts']['minItems']=1
            variant['required'].append('material_parts')
        answer,usage,resolved=delegate(messages,schema,model,max_output_tokens,timeout=timeout)
        for check in answer['checks']:
            parts=check.get('material_parts',[])
            if not 1<=len(parts)<=3:raise ValueError('Verification needs material claim parts.')
            for part in parts:
                if part['status'] not in ('supported','contradicted','unverified'):raise ValueError('Unknown material-part status.')
                if part['status']!='unverified' and not part['evidence_ids']:raise ValueError('Decisive material parts need cited evidence.')
                if any(i not in ids for i in part['evidence_ids']):raise ValueError('Material-part evidence was not read.')
            original=check['status']
            if original=='supported' and any(p['status']!='supported' for p in parts) or original=='contradicted' and not any(p['status']=='contradicted' for p in parts):
                check['status']='unverified';check['model_status_before_control']=original
                check['reason']='Material-part control: at least one material assertion is unresolved. '+check['reason']
                if not check['remaining_checks']:check['remaining_checks']=['Confirm every unresolved material assertion against stronger evidence or the project team.']
        return answer,usage,resolved
    return call
