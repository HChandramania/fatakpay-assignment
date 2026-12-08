"""Hosted runtime around the frozen v3 contract; no model/annotation changes."""
from __future__ import annotations
from dataclasses import dataclass
import json
import math
from time import perf_counter,sleep
from typing import Mapping
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError,URLError
from urllib.parse import quote

from src.audit import validate_call
from src.provider_config import ProviderConfig
from src.llm import check_permission
from src.llm_v3 import PROMPT as V3_PROMPT,validate_output
from src.partition import digest

ENDPOINTS=('agent_profanity','customer_profanity','privacy_violation')
BASES={'groq':'https://api.groq.com/openai/v1','openrouter':'https://openrouter.ai/api/v1'}


def object_schema(properties: dict) -> dict:
    return {'type':'object','properties':properties,'required':list(properties),'additionalProperties':False}


def array_schema(items: dict) -> dict:return {'type':'array','items':items}


def response_schema() -> dict:
    integer={'type':'integer'};string={'type':'string'};ids=array_schema(integer)
    span=object_schema({'utterance_id':integer,'quote':{'type':'string','minLength':1}})
    triple=object_schema({'request_id':integer,'response_id':integer,'completion_id':integer,
        'acceptance_kind':{'type':'string','enum':['explicit','contextual']},'acceptance_quote':{'type':'string','minLength':1}})
    events=object_schema({k:array_schema(triple) if k=='verification_completion' else ids for k in
        ('verification_request','verification_response','verification_completion','financial_disclosure','ambiguous')})
    spans=object_schema({k:array_schema(span) for k in ('verification_request','verification_response','verification_completion','financial_disclosure')})
    uncertain=object_schema({k:ids for k in ('agent_profanity','customer_profanity','verification_request','verification_response','verification_completion','financial_disclosure')})
    rationale=object_schema({'utterance_ids':ids,'text':{'type':'string','minLength':1,'maxLength':400}})
    return object_schema({'labels':object_schema({e:{'type':'string','enum':['present','absent','ambiguous']} for e in ENDPOINTS}),
        'evidence':object_schema({e:ids for e in ENDPOINTS}),'events':events,'event_spans':spans,
        'uncertain_events':uncertain,'ambiguity_reasons':array_schema(string),
        'explanations':object_schema({e:rationale for e in ENDPOINTS})})


PROMPT=V3_PROMPT+'''
Additionally return explanations for each of the three endpoints. Each explanation is
{utterance_ids: [original IDs], text: concise explanation no longer than 400 characters}.
Positive explanations must reference all positive evidence. Explain ambiguity without
inventing successful verification. Explain absence as lack of detected evidence, not a
guarantee. Resolve evidence text only from the transcript; no invented quotes or facts.
All JSON fields in the supplied schema are required, even when arrays are empty.'''
PROMPT+='''
Provider representation override ONLY: do not count character positions yourself.
For event_spans return {utterance_id,quote}, where quote is an exact, nonempty, uniquely
occurring substring of that utterance. For triples return acceptance_quote instead of
acceptance_span. The local adapter resolves exact quotes to original character offsets
before applying the unchanged v3 validator. Quote only the acceptance words for acceptance;
quote only the financial assertion for FD, excluding preceding thanks. Never invent or
paraphrase quotes. All substantive rubric, labels, evidence and uncertainty rules remain
unchanged. Explanations must be NONEMPTY for absent endpoints as well as positives.'''


def ground_quotes(value: dict,call: list[dict]) -> dict:
    """Pure exact matching, not event detection or a substitute classifier."""
    from copy import deepcopy
    result=deepcopy(value)
    def locate(i,quote):
        if type(i) is not int or not 0<=i<len(call) or not isinstance(quote,str) or not quote:
            raise ValueError('QUOTE_REFERENCE_INVALID')
        text=call[i]['text']
        if text.count(quote)!=1:raise ValueError('QUOTE_NOT_UNIQUELY_GROUNDED')
        start=text.index(quote);return [start,start+len(quote)]
    for event,spans in result.get('event_spans',{}).items():
        for index,s in enumerate(spans):
            if 'quote' in s:
                if set(s)!={'utterance_id','quote'}:raise ValueError('QUOTE_FIELDS_INVALID')
                start,end=locate(s['utterance_id'],s['quote'])
                spans[index]={'utterance_id':s['utterance_id'],'start':start,'end':end}
    for triple in result.get('events',{}).get('verification_completion',[]):
        if 'acceptance_quote' in triple:
            triple['acceptance_span']=locate(triple['completion_id'],triple.pop('acceptance_quote'))
    return result


@dataclass(frozen=True)
class Settings:
    provider: ProviderConfig
    timeout_seconds: float=30
    max_retries: int=1
    input_usd_per_million: float | None=None
    output_usd_per_million: float | None=None

    @classmethod
    def from_env(cls,env: Mapping[str,str]) -> 'Settings':
        values=dict(env);name=values.get('LLM_PROVIDER','groq').strip().lower()
        if name not in BASES:raise ValueError('LLM_PROVIDER_INVALID')
        values['LLM_BASE_URL']=values.get('LLM_BASE_URL','').strip() or BASES[name]
        values['LLM_MODEL']=values.get('LLM_MODEL','') or values.get(name.upper()+'_MODEL','')
        values['LLM_API_KEY']=values.get('LLM_API_KEY','') or values.get(name.upper()+'_API_KEY','')
        config=ProviderConfig.from_env(values)
        timeout=float(values.get('LLM_TIMEOUT_SECONDS','30'));retries=int(values.get('LLM_MAX_RETRIES','1'))
        if not math.isfinite(timeout) or not 1<=timeout<=60 or not 0<=retries<=2:raise ValueError('LLM_BOUNDS_INVALID')
        rates=[]
        for key in ('LLM_INPUT_USD_PER_MILLION','LLM_OUTPUT_USD_PER_MILLION'):
            raw=values.get(key,'').strip();rate=float(raw) if raw else None
            if rate is not None and (not math.isfinite(rate) or rate<0):raise ValueError('LLM_PRICE_INVALID')
            rates.append(rate)
        return cls(config,timeout,retries,*rates)


class ProviderFailure(Exception):
    def __init__(self,code: str,retryable: bool=False):
        self.code=code;self.retryable=retryable
        super().__init__(code)


def check_config(settings: Settings) -> None:
    c=settings.provider
    if not c.api_key or not c.model:raise ProviderFailure('MISSING_CREDENTIALS_OR_MODEL')
    if not c.external_enabled:raise ProviderFailure('EXTERNAL_PROCESSING_DISABLED')
    if c.provider not in BASES or c.base_url.rstrip('/')!=BASES[c.provider]:raise ProviderFailure('DESTINATION_INVALID')


def request_json(settings: Settings,method: str,path: str,body: dict | None=None) -> dict:
    check_config(settings)
    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    request=Request(settings.provider.base_url.rstrip('/')+path,
        data=json.dumps(body).encode() if body is not None else None,method=method,
        headers={'Authorization':'Bearer '+settings.provider.api_key,'Content-Type':'application/json',
                 'User-Agent':'fatakpay-assignment/1.0'})
    try:
        with build_opener(NoRedirect).open(request,timeout=settings.timeout_seconds) as response:
            raw=response.read(256001)
            if len(raw)>256000:raise ProviderFailure('RESPONSE_TOO_LARGE')
            value=json.loads(raw)
            if not isinstance(value,dict):raise ProviderFailure('PROVIDER_RESPONSE_INVALID')
            return value
    except HTTPError as error:
        # Never expose response bodies, request reprs, headers or credentials.
        code=error.code
        try:machine_code=json.loads(error.read(65536)).get('error',{}).get('code')
        except (ValueError,TypeError,AttributeError):machine_code=None
        error.close()
        retry_after=error.headers.get('retry-after') if error.headers else None
        label={400:'STRUCTURED_REQUEST_REJECTED',401:'AUTHENTICATION_FAILED',403:'ACCESS_DENIED',
               404:'MODEL_OR_ROUTE_NOT_FOUND',402:'PROVIDER_CREDIT_REQUIRED',429:'RATE_LIMITED'}.get(code,'PROVIDER_HTTP_FAILURE')
        if code==400 and machine_code=='json_validate_failed':label='PROVIDER_GENERATION_FAILED'
        failure=ProviderFailure(label,code==429 or code>=500)
        try:failure.retry_after_seconds=min(60.,max(0.,float(retry_after))) if retry_after else 0.
        except ValueError:failure.retry_after_seconds=0.
        raise failure from None
    except (URLError,TimeoutError,OSError):raise ProviderFailure('CONNECTION_OR_TIMEOUT',True) from None
    except (json.JSONDecodeError,UnicodeDecodeError):raise ProviderFailure('PROVIDER_RESPONSE_INVALID') from None


def complete(settings: Settings,body: dict,transport=None) -> tuple[dict,int]:
    sender=transport or request_json
    for attempt in range(settings.max_retries+1):
        try:return sender(settings,'POST','/chat/completions',body),attempt+1
        except ProviderFailure as error:
            if not error.retryable or attempt==settings.max_retries:
                error.attempts=attempt+1
                raise
            sleep(max(min(.25*2**attempt,1.),getattr(error,'retry_after_seconds',0.)))
    raise AssertionError('unreachable')


def format_request(model: str,schema: dict,messages: list[dict],tokens: int) -> dict:
    return {'model':model,'temperature':0,'max_tokens':tokens,
        'response_format':{'type':'json_schema','json_schema':{'name':'loan_collection_v3','strict':True,'schema':schema}},
        'messages':messages}


def content(response: dict) -> dict:
    try:
        choice=response['choices'][0]
        if choice.get('finish_reason') not in ('stop',None):raise ProviderFailure('INCOMPLETE_MODEL_RESPONSE')
        if choice['message'].get('refusal'):raise ProviderFailure('MODEL_REFUSAL')
        value=json.loads(choice['message']['content'])
        if not isinstance(value,dict):raise ProviderFailure('STRUCTURED_RESPONSE_INVALID')
        return value
    except (KeyError,IndexError,TypeError,json.JSONDecodeError):raise ProviderFailure('STRUCTURED_RESPONSE_INVALID') from None


def validate(value: dict,call: list[dict]) -> dict:
    if not isinstance(value,dict) or 'explanations' not in value:raise ValueError('EXPLANATIONS_REQUIRED')
    result={k:v for k,v in value.items() if k!='explanations'}
    validate_output(result,call)
    explanations=value['explanations']
    if not isinstance(explanations,dict) or set(explanations)!=set(ENDPOINTS):raise ValueError('EXPLANATIONS_INVALID')
    for endpoint,explanation in explanations.items():
        if not isinstance(explanation,dict) or set(explanation)!={'utterance_ids','text'}:raise ValueError('EXPLANATION_FIELDS_INVALID')
        ids=explanation['utterance_ids'];text=explanation['text']
        if (not isinstance(text,str) or not text.strip() or len(text)>400 or not isinstance(ids,list)
            or any(type(i) is not int or not 0<=i<len(call) for i in ids) or len(ids)!=len(set(ids))):raise ValueError('EXPLANATION_EVIDENCE_INVALID')
        if endpoint!='privacy_violation' and any(call[i]['speaker']!=('Agent' if endpoint=='agent_profanity' else 'Customer') for i in ids):raise ValueError('EXPLANATION_SPEAKER_INVALID')
        if not set(result['evidence'][endpoint]).issubset(ids):raise ValueError('EXPLANATION_SUPPORT_MISSING')
    return value


def token_usage(response: dict) -> dict:
    usage=response.get('usage') or {}
    return {k:usage[k] for k in ('prompt_tokens','completion_tokens','total_tokens')
            if type(usage.get(k)) is int and usage[k]>=0}


def estimated_cost(usage: dict,settings: Settings) -> float | None:
    if settings.input_usd_per_million is None or settings.output_usd_per_million is None:return None
    if 'prompt_tokens' not in usage or 'completion_tokens' not in usage:return None
    return (usage['prompt_tokens']*settings.input_usd_per_million+usage['completion_tokens']*settings.output_usd_per_million)/1_000_000


def smoke(settings: Settings,transport=None) -> dict:
    start=perf_counter();attempts=0
    try:
        check_config(settings)
        sender=transport or request_json
        if settings.provider.provider=='openrouter':
            pieces=settings.provider.model.split('/',1)
            if len(pieces)!=2 or any(piece in ('','.','..') for piece in pieces):
                raise ProviderFailure('MODEL_ID_INVALID')
            path='/model/'+quote(pieces[0],safe='')+'/'+quote(pieces[1],safe=':')
            metadata=sender(settings,'GET',path)
            item=metadata.get('data')
            models=[item] if isinstance(item,dict) else []
        else:
            metadata=sender(settings,'GET','/models')
            models=metadata.get('data',[])
        model=next((v for v in models if isinstance(v,dict) and v.get('id')==settings.provider.model),None)
        if model is None:raise ProviderFailure('CONFIGURED_MODEL_NOT_LISTED')
        if settings.provider.provider=='openrouter' and 'structured_outputs' not in model.get('supported_parameters',[]):
            raise ProviderFailure('MODEL_STRUCTURED_OUTPUTS_NOT_ADVERTISED')
        body=format_request(settings.provider.model,object_schema({'ready':{'type':'boolean'}}),
            [{'role':'user','content':'Connectivity check with synthetic content only. Return ready=true in the required JSON schema.'}],64)
        response,attempts=complete(settings,body,transport)
        value=content(response)
        if set(value)!={'ready'} or value['ready'] is not True:raise ProviderFailure('STRUCTURED_SMOKE_INVALID')
        usage=token_usage(response)
        return {'status':'ok','mechanism':'json_schema_strict','verification':'Configured model listed; strict schema request accepted and response validated.',
            'provider':settings.provider.provider,'model':settings.provider.model,'attempts':attempts,
            'latency_ms':(perf_counter()-start)*1000,'usage':usage,'estimated_cost_usd':estimated_cost(usage,settings)}
    except ProviderFailure as error:
        return {'status':'unavailable','error':error.code,'attempts':getattr(error,'attempts',attempts),'latency_ms':(perf_counter()-start)*1000,'usage':{},'estimated_cost_usd':None}


def infer(call: list[dict],settings: Settings,permission: dict | None=None,transport=None) -> dict:
    start=perf_counter();attempts=0;usage={}
    try:
        if validate_call(call):raise ValueError('INVALID_CALL')
        check_config(settings)
        check_permission(call,settings.provider,permission)
        text=json.dumps(call,ensure_ascii=False)
        if len(text)>24000 or len(call)>200:raise ValueError('LLM_CONTEXT_LIMIT')
        body=format_request(settings.provider.model,response_schema(),
            [{'role':'system','content':PROMPT},{'role':'user','content':text}],5000)
        sender=transport or request_json
        for attempt in range(settings.max_retries+1):
            attempts=attempt+1
            try:
                response=sender(settings,'POST','/chat/completions',body)
                received=token_usage(response)
                for key,value in received.items():usage[key]=usage.get(key,0)+value
                try:result=validate(ground_quotes(content(response),call),call)
                except (ValueError,ProviderFailure):
                    if attempt==settings.max_retries:raise ProviderFailure('OUTPUT_VALIDATION_FAILED') from None
                    body['messages'].append({'role':'system','content':'The last response failed local validation. Return complete JSON with NONEMPTY concise explanations and exactly grounded character offsets, roles and event ordering. Do not invent events.'})
                    continue
                return {'status':'ok','result':result,'provider':settings.provider.provider,'model':settings.provider.model,
                    'latency_ms':(perf_counter()-start)*1000,'attempts':attempts,'usage':usage,
                    'usage_scope':'received provider responses, including validation retries',
                    'estimated_cost_usd':estimated_cost(usage,settings),'prompt_sha256':digest(PROMPT)}
            except ProviderFailure as error:
                if not error.retryable or attempt==settings.max_retries:
                    error.attempts=attempts;raise
                sleep(max(min(.25*2**attempt,1.),getattr(error,'retry_after_seconds',0.)))
        raise ProviderFailure('OUTPUT_VALIDATION_FAILED')
    except ProviderFailure as error:
        return {'status':'error' if error.code=='OUTPUT_VALIDATION_FAILED' else 'unavailable','error':error.code,'attempts':getattr(error,'attempts',attempts),
            'latency_ms':(perf_counter()-start)*1000,'usage':usage,'estimated_cost_usd':estimated_cost(usage,settings)}
    except (ValueError,KeyError,TypeError,AttributeError):
        return {'status':'error','error':'INPUT_PERMISSION_OR_OUTPUT_VALIDATION_FAILED','attempts':attempts,
            'latency_ms':(perf_counter()-start)*1000,'usage':usage,'estimated_cost_usd':estimated_cost(usage,settings)}
