"""Durable sequential request ledger; reserve before calling, never retry uncertain attempts."""
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import time
import uuid


def write_json(path, value):
    """Atomically replace a JSON file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name('.'+path.name+'.'+uuid.uuid4().hex)
    try:
        with temporary.open('w') as stream:
            json.dump(value, stream, indent=2, ensure_ascii=False)
            stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)

RATES={'gpt-5.4-nano-2026-03-17':{'input':.20,'cached':.02,'output':1.25},
       'text-embedding-3-small':{'input':.02,'cached':.02,'output':0}}
PRICING={'checked_at':'2026-11-17','sources':['https://developers.openai.com/api/docs/models/gpt-5.4-nano',
    'https://developers.openai.com/api/docs/models/text-embedding-3-small'],
    'notice':'Standard public USD token rates, not an invoice/account-specific billing promise. Model availability must be checked; no automatic substitution.'}


def estimate(model,usage):
    rates=RATES[model]
    if model=='text-embedding-3-small':
        tokens=usage.get('total_tokens')
        if not isinstance(tokens,int) or tokens<0:raise ValueError('Embedding usage unknown.')
        return tokens*rates['input']/1_000_000
    input_tokens=usage.get('input_tokens');output=usage.get('output_tokens')
    cached=usage.get('input_tokens_details',{}).get('cached_tokens',0)
    if any(not isinstance(v,int) or v<0 for v in (input_tokens,output,cached)) or cached>input_tokens:
        raise ValueError('Provider token usage missing/invalid.')
    return ((input_tokens-cached)*rates['input']+cached*rates['cached']+output*rates['output'])/1_000_000


class PaidLedger:
    def __init__(self,directory,limit,provider):
        if not isinstance(limit,(int,float)) or not math.isfinite(limit) or not 0<limit<=5:raise ValueError('Choose an explicit USD ceiling greater than zero and at most 5.')
        self.directory=Path(directory);self.directory.mkdir(parents=True,exist_ok=True)
        self.limit=limit;self.provider=provider;self.run_id=None;self.halt_reason=None

    def records(self):return [json.loads(p.read_text()) for p in sorted(self.directory.glob('*.json'))]

    def summary(self):
        records=self.records();known=sum(r.get('estimated_cost_usd',0) or 0 for r in records)
        uncertain=[r for r in records if r['status']!='completed' or r.get('estimated_cost_usd') is None]
        return {'physical_provider_attempts':len(records),'estimated_known_cost_usd':known,
            'unknown_or_interrupted_attempts':len(uncertain),'ceiling_usd':self.limit,'pricing':PRICING}

    def request(self,endpoint,payload,timeout=25):
        if endpoint not in ('responses','embeddings') or payload['model'] not in RATES:raise ValueError('Unpriced endpoint/model; inspect configuration before spending.')
        summary=self.summary()
        if summary['unknown_or_interrupted_attempts']:
            self.halt_reason='uncertain_provider_usage'
            raise RuntimeError('An earlier provider attempt has uncertain usage; reconcile its record before making more paid calls.')
        rates=RATES[payload['model']]
        # UTF-8 bytes plus generous framing/schema allowance; no cached-input discount assumed.
        reserve=((len(json.dumps(payload,ensure_ascii=False).encode())+4096)*rates['input']+payload.get('max_output_tokens',0)*rates['output'])/1_000_000
        if summary['estimated_known_cost_usd']+reserve>self.limit:
            self.halt_reason='spending_reservation_blocked'
            raise RuntimeError('Request reservation would exceed the development spending ceiling.')
        sequence=len(self.records())+1;path=self.directory/(str(sequence).zfill(5)+'.json')
        record={'sequence':sequence,'run_id':self.run_id,'endpoint':endpoint,'model':payload['model'],
            'request_sha256':hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest(),
            'status':'started','usage':None,'estimated_cost_usd':None,'reserved_usd':reserve,
            'started_at':dt.datetime.now(dt.timezone.utc).isoformat()}
        write_json(path,record);started=time.monotonic()
        try:
            response=self.provider(endpoint,payload,timeout=timeout)
            usage=response.get('usage');cost=estimate(payload['model'],usage or {})
            record.update(status='completed',usage=usage,estimated_cost_usd=cost,
                provider_status=response.get('status'),seconds=round(time.monotonic()-started,4))
            write_json(path,record)
            if cost>reserve:raise RuntimeError('Actual token estimate exceeded the conservative reservation; stop and inspect billing assumptions.')
            return response
        except Exception as error:
            self.halt_reason='failed_or_uncertain_provider_attempt'
            record.update(status='failed_or_uncertain',error=str(error),seconds=round(time.monotonic()-started,4))
            write_json(path,record);raise
