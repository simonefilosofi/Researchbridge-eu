"""Anthropic adapter for evaluation judges only. Credentials remain local and are never logged.

The application pipeline keeps using OpenAI. Judge calls whose model starts with
``claude-`` are routed here by ``openai_client.request`` through the endpoint name
``anthropic_messages``, so the existing PaidLedger reservation and request records
still apply. Usage is returned in the OpenAI-like shape that ``evaluation_transport``
already prices.
"""
import copy
import json

JUDGE_MODEL = 'claude-opus-5-5'
# Opus 5.5 always thinks; effort is the only depth control (model default: medium).
JUDGE_EFFORT = 'high'
# Thinking shares max_tokens with the answer, so the callers' GPT-era output limits are raised.
MIN_MAX_TOKENS = 16000
# Standard Claude API USD / million tokens (Opus 5.5: $4 input, $20 output, $0.20 cache reads).
RATES = {JUDGE_MODEL: {'input': 4.0, 'cached': .2, 'output': 20.0}}
PRICING_SOURCE = 'https://platform.claude.com/docs/en/about-claude/pricing'

# Structured outputs reject these keywords; they are removed from the request and checked in code.
UNSUPPORTED = ('minimum', 'maximum', 'exclusiveMinimum', 'exclusiveMaximum', 'multipleOf',
               'minLength', 'maxLength', 'minItems', 'maxItems', 'uniqueItems')


def api_schema(schema):
    """Copy of a strict JSON schema without the constraints structured outputs does not support."""
    if isinstance(schema, dict):
        return {k: api_schema(v) for k, v in schema.items() if k not in UNSUPPORTED}
    if isinstance(schema, list):
        return [api_schema(v) for v in schema]
    return schema


def check_constraints(value, schema, path='$'):
    """Enforce the removed numeric, string and array constraints after parsing."""
    if not isinstance(schema, dict):
        return
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if 'minimum' in schema and value < schema['minimum']:
            raise ValueError(f'Judge output below minimum at {path}.')
        if 'maximum' in schema and value > schema['maximum']:
            raise ValueError(f'Judge output above maximum at {path}.')
    if isinstance(value, str):
        if len(value) < schema.get('minLength', 0) or len(value) > schema.get('maxLength', len(value)):
            raise ValueError(f'Judge output string length out of range at {path}.')
    if isinstance(value, list):
        if len(value) < schema.get('minItems', 0) or len(value) > schema.get('maxItems', len(value)):
            raise ValueError(f'Judge output array length out of range at {path}.')
        for i, item in enumerate(value):
            check_constraints(item, schema.get('items', {}), f'{path}[{i}]')
    if isinstance(value, dict):
        for key, item in value.items():
            check_constraints(item, schema.get('properties', {}).get(key, {}), f'{path}.{key}')


def payload(messages, model, max_output_tokens, schema=None):
    """Build a Messages API request from OpenAI-style role/content messages."""
    system = '\n\n'.join(m['content'] for m in messages if m['role'] == 'system')
    turns = [{'role': m['role'], 'content': m['content']} for m in messages if m['role'] != 'system']
    body = {'model': model, 'max_tokens': max(int(max_output_tokens), MIN_MAX_TOKENS),
            'messages': turns, 'output_config': {'effort': JUDGE_EFFORT}}
    if system:
        body['system'] = system
    if schema is not None:
        body['output_config']['format'] = {'type': 'json_schema', 'schema': api_schema(copy.deepcopy(schema))}
    return body


def request(body, timeout=90):
    """Send one Messages API request; no automatic retry so the ledger never double-counts."""
    try:
        import anthropic
    except ImportError:
        raise RuntimeError('Install the evaluation requirements (anthropic) to use a Claude judge.') from None
    client = anthropic.Anthropic(max_retries=0, timeout=max(timeout, 300))
    try:
        response = client.messages.create(**body)
    except anthropic.AuthenticationError:
        raise RuntimeError('Anthropic authentication failed; set ANTHROPIC_API_KEY or run `ant auth login`.') from None
    except anthropic.RateLimitError:
        raise RuntimeError('Anthropic rate limit reached. No automatic retry.') from None
    except anthropic.APIStatusError as error:
        raise RuntimeError(f'Anthropic HTTP {error.status_code}; check model access or request compatibility. No automatic retry.') from None
    except anthropic.APIConnectionError:
        raise RuntimeError('Anthropic connection failed or timed out. No automatic retry.') from None
    usage = response.usage
    cached = usage.cache_read_input_tokens or 0
    written = usage.cache_creation_input_tokens or 0
    return {'model': response.model, 'stop_reason': response.stop_reason,
            'text': ''.join(b.text for b in response.content if b.type == 'text'),
            'usage': {'input_tokens': usage.input_tokens + cached + written, 'output_tokens': usage.output_tokens,
                      'input_tokens_details': {'cached_tokens': cached}}}


def text(response):
    """Return the answer text, refusing incomplete or declined responses."""
    if response.get('stop_reason') == 'refusal':
        raise RuntimeError('The judge model declined the request.')
    if response.get('stop_reason') == 'max_tokens':
        raise RuntimeError('Judge response hit max_tokens; no grade is recorded.')
    if not response.get('text', '').strip():
        raise ValueError('The judge model returned no text.')
    return response['text']


def parse_structured(response, schema):
    answer = json.loads(text(response))
    check_constraints(answer, schema)
    return answer
