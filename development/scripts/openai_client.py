"""Small OpenAI HTTP adapter. Credentials remain local and are never logged."""
import json
import math
import os
from pathlib import Path
import urllib.error
import urllib.request

try:
    from .execution_budget import current_budget
    from . import anthropic_client
except ImportError:
    from execution_budget import current_budget
    import anthropic_client

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EMBEDDING_MODEL = 'text-embedding-3-small'
DEFAULT_GENERATION_MODEL = 'gpt-5.4-nano-2026-03-17'


def load_environment(path=None):
    path = Path(path) if path else ROOT / '.env'
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            key, separator, value = line.partition('=')
            if separator and key.strip() in ('OPENAI_API_KEY','RAG_EMBEDDING_MODEL','RAG_GENERATION_MODEL'):
                os.environ.setdefault(key.strip(), value.strip().strip('\"\''))
    return {'embedding_model':os.getenv('RAG_EMBEDDING_MODEL') or DEFAULT_EMBEDDING_MODEL,
            'generation_model':os.getenv('RAG_GENERATION_MODEL') or DEFAULT_GENERATION_MODEL,
            'key_configured':bool(os.getenv('OPENAI_API_KEY'))}


class NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError('Unexpected API redirect; request stopped.')


def request(endpoint, payload, timeout=90):
    load_environment()
    key = os.getenv('OPENAI_API_KEY')
    if not key and endpoint != 'anthropic_messages':
        raise RuntimeError('OPENAI_API_KEY is missing. Configure the ignored local .env file or environment.')
    if endpoint == 'anthropic_messages':
        # Claude judges only; routed here so ledgers patching `request` still record them.
        return anthropic_client.request(payload, timeout=timeout)
    if endpoint not in ('embeddings','responses'):
        raise ValueError('Unsupported OpenAI endpoint.')
    req = urllib.request.Request('https://api.openai.com/v1/' + endpoint,
                                 data=json.dumps(payload).encode(),
                                 headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    try:
        with urllib.request.build_opener(NoRedirects).open(req,timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        # Do not include request headers, credentials or a raw remote error body.
        raise RuntimeError(f'OpenAI HTTP {error.code}; check credentials, model access, quota or request compatibility. No automatic retry.') from None
    except (urllib.error.URLError,TimeoutError) as error:
        raise RuntimeError('OpenAI connection failed or timed out. No automatic retry; successful embedding batches remain cached.') from None


def tracked_request(endpoint,payload,timeout=90):
    budget=current_budget()
    if budget is None:return request(endpoint,payload,timeout=timeout)
    kind='embedding_calls' if endpoint=='embeddings' else 'model_calls'
    event=budget.reserve(kind,payload['model']);event['usage']=None
    try:
        response=request(endpoint,payload,timeout=budget.timeout(min(timeout,25)))
    except Exception:
        event['status']='failed';raise
    event.update(status='completed',usage=response.get('usage'))
    return response


def normalise(vector):
    if not vector or any(not isinstance(x,(int,float)) or not math.isfinite(x) for x in vector):
        raise ValueError('Embedding must contain finite numeric values.')
    norm = math.sqrt(sum(x*x for x in vector))
    if not norm:
        raise ValueError('Embedding has zero norm.')
    return [x/norm for x in vector]


def embed(texts, model, timeout=90):
    if not texts or any(not text.strip() for text in texts):
        raise ValueError('Embedding inputs must be nonempty.')
    response = tracked_request('embeddings',{'model':model,'input':texts,'encoding_format':'float'},timeout=timeout)
    rows = sorted(response.get('data',[]),key=lambda r:r['index'])
    if [r['index'] for r in rows] != list(range(len(texts))):
        raise ValueError('Embedding response indices do not match the input batch.')
    vectors = [normalise(row['embedding']) for row in rows]
    if len({len(v) for v in vectors}) != 1:
        raise ValueError('Embedding dimensions are inconsistent.')
    return vectors,response.get('usage',{}),response.get('model',model)


def structured_response(messages, schema, model, max_output_tokens=1800, timeout=90):
    if model.startswith('claude-'):
        # Evaluation judges on Claude: same call contract, Anthropic structured outputs.
        response=tracked_request('anthropic_messages',anthropic_client.payload(messages,model,max_output_tokens,schema),timeout=timeout)
        return anthropic_client.parse_structured(response,schema),response.get('usage',{}),response.get('model',model)
    payload={'model':model,'input':messages,'store':False,'max_output_tokens':max_output_tokens,
             'text':{'format':{'type':'json_schema','name':'research_connections','strict':True,'schema':schema}}}
    if model.startswith('gpt-5'):
        payload['reasoning']={'effort':'none'}
    response=tracked_request('responses',payload,timeout=timeout)
    if response.get('status')!='completed':
        raise RuntimeError('Model response incomplete; no recommendation is published.')
    content=[c for item in response.get('output',[]) for c in item.get('content',[])]
    if any(c.get('type')=='refusal' for c in content):
        raise RuntimeError('The model declined the request.')
    # Keep message boundaries: concatenating two complete JSON messages is invalid.
    texts=[''.join(c.get('text','') for c in item.get('content',[]) if c.get('type')=='output_text')
           for item in response.get('output',[])]
    texts=[text for text in texts if text.strip()]
    if not texts:
        raise ValueError('The model returned no structured text.')
    answer=json.loads(texts[0])
    if any(text!=texts[0] for text in texts[1:]):
        raise ValueError('Conflicting structured messages; no answer is selected.')
    return answer,response.get('usage',{}),response.get('model',model)
