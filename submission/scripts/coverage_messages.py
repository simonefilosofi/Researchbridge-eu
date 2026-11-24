"""Deterministic explanations for evidence gaps; no inference of market absence."""
MESSAGES={
    'industry':{
        'explanation':'No supported industry application can be published from the evidence read in this run. The retained industry pilot covers heat-pump and forest-inventory workflows. An evidence gap does not establish that no real market need or commercial application exists.',
        'next_step':'Review additional relevant industry sources and discuss the current workflow, unmet needs and purchasing criteria with stakeholders before making a market claim.'},
    'scientific':{
        'explanation':'No academic collaboration lead could be supported from the evidence read in this run. This does not establish that no suitable university or research group exists in Europe.',
        'next_step':'Refine the required contribution or extend the retained academic evidence, then verify methods, current activity, access and interest with the potential collaborator.'}}


def explain_coverage_gaps(roles):
    return [dict(role=role,**MESSAGES[role]) for role in sorted(set(roles))]
