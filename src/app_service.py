"""In-memory app orchestration; frozen engines, explicit consent, no input logging."""
from __future__ import annotations
from functools import lru_cache
import hashlib
import json
from pathlib import Path
from time import perf_counter
from src.audit import validate_call
from src.partition import digest
from src.detection_v3 import rules
from src.detection_phase8 import rules as phase8_rules
from src.llm_runtime import Settings,check_config,ProviderFailure
from src.llm_release import infer
from src.synthetic_challenges import challenges

METHODS={'Regex':'rules','Regex (Phase 8)':'phase8_rules','Machine learning':'ml','LLM':'llm','Machine learning (Phase 10)':'ml_final','LLM (Phase 10 split)':'llm_final'}
ENDPOINTS={'Agent profanity':'agent_profanity','Customer profanity':'customer_profanity','Privacy violation':'privacy_violation'}


def parse_upload(raw: bytes) -> list[dict]:
    if len(raw)>2_000_000:raise ValueError('UPLOAD_TOO_LARGE')
    try:call=json.loads(raw.decode('utf-8-sig'))
    except (ValueError,UnicodeDecodeError):raise ValueError('INVALID_JSON') from None
    if not isinstance(call,list) or len(call)>200:raise ValueError('INVALID_CALL_SIZE')
    if validate_call(call):raise ValueError('INVALID_CONVERSATION_SCHEMA_OR_TIMESTAMPS')
    if sum(len(u['text']) for u in call)>100000:raise ValueError('TEXT_TOO_LARGE')
    return call


def synthetic_permission(call: list[dict],settings: Settings) -> dict | None:
    # A user checkbox alone cannot turn an arbitrary upload into authorized synthetic data.
    if digest(call) not in {digest(c['call']) for c in challenges()}:return None
    return dict(owner_authorized=True,deidentification_reviewed=True,provider=settings.provider.provider,
        model=settings.provider.model,base_url=settings.provider.base_url,approved_payload_sha256=[digest(call)],
        approved_by='owner_independent_synthetic_demo_instruction',
        reference='Explicit owner request for independent synthetic demonstrations',
        deidentification_reference='Exact locally authored synthetic fixture, not a redacted customer record')


def processing_permission(call: list[dict],settings: Settings,env: dict,consent: bool) -> tuple[dict | None,str]:
    if not consent:return None,'EXTERNAL_CONSENT_REQUIRED'
    permission=synthetic_permission(call,settings)
    if permission:return permission,''
    if env.get('APP_PRIVATE_LLM_ENABLED','false').casefold()!='true':return None,'PRIVATE_EXTERNAL_PROCESSING_NOT_AUTHORIZED'
    name=env.get('LLM_PERMISSION_FILE','')
    if not name:return None,'REVIEWED_PERMISSION_FILE_REQUIRED'
    path=Path(name).resolve()
    if not path.is_relative_to(Path('results/private').resolve()) or not path.is_file() or path.stat().st_size>65536:
        return None,'PERMISSION_FILE_INVALID'
    try:permission=json.loads(path.read_text(encoding='utf-8'))
    except (OSError,ValueError):return None,'PERMISSION_FILE_INVALID'
    from src.llm import check_permission
    try:check_permission(call,settings.provider,permission)
    except (ValueError,TypeError,AttributeError):return None,'PRIVATE_PAYLOAD_NOT_APPROVED'
    if not permission.get('deidentification_reference'):return None,'REVIEWED_DEIDENTIFICATION_REFERENCE_REQUIRED'
    return permission,''


@lru_cache(maxsize=2)
def _load_trusted_model(path_string: str,expected: str):
    import joblib
    path=Path(path_string)
    if not expected or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:raise ValueError('MODEL_INTEGRITY_MISMATCH')
    return joblib.load(path)


def model_configuration(env: dict) -> tuple[Path,str]:
    path=Path(env.get('APP_MODEL_PATH','models/weak_tfidf_v3.joblib')).resolve()
    expected=env.get('APP_MODEL_SHA256','')
    freeze=Path('results/private/accepted_v3_freeze.json')
    if not expected and freeze.is_file():
        # Read only artifact hashes, never annotations or transcripts.
        try:expected=json.loads(freeze.read_text())['files'].get('models/weak_tfidf_v3.joblib','')
        except (ValueError,KeyError,TypeError):expected=''
    return path,expected


def availability(env: dict) -> dict:
    path,expected=model_configuration(env)
    state={'rules':True,'ml':path.is_file() and bool(expected),'llm':False,'provider':env.get('LLM_PROVIDER','groq')}
    try:
        settings=Settings.from_env(env);check_config(settings)
        state.update(llm=True,provider=settings.provider.provider,model=settings.provider.model)
    except (ValueError,ProviderFailure,TypeError):pass
    return state


def run_method(call: list[dict],method: str,env: dict,consent: bool=False,llm_sender=None,endpoints=None) -> dict:
    start=perf_counter()
    if validate_call(call):return dict(status='unavailable',error='INVALID_CALL',latency_ms=0,provider='Local')
    if method in ('llm','llm_final'):
        try:
            settings=Settings.from_env(env)
            permission,reason=processing_permission(call,settings,env,consent)
            if reason:return dict(status='unavailable',error=reason,latency_ms=0,attempts=0,provider=settings.provider.provider)
            if method=='llm_final':
                from src.llm_final_runtime import _request
                from src.detection_v3 import empty_result
                requested=set(endpoints) if endpoints is not None else {'agent_profanity','customer_profanity','privacy_violation'}
                selected_tasks=[task for task,es in [('profanity',{'agent_profanity','customer_profanity'}),('privacy',{'privacy_violation'})] if requested & es]
                tasks={task:_request(call,task,settings,permission) for task in selected_tasks}
                result=empty_result()
                for task,endpoints in [('profanity',('agent_profanity','customer_profanity')),('privacy',('privacy_violation',))]:
                    output=tasks.get(task,{'status':'not_requested'})
                    for endpoint in endpoints:
                        result['labels'][endpoint]=output['result']['labels'][endpoint] if output['status']=='ok' else 'unavailable'
                        result['evidence'][endpoint]=output['result']['evidence'][endpoint] if output['status']=='ok' else []
                    if task=='privacy' and output['status']=='ok':
                        result['events']=output['result']['events'];result['event_spans']=output['result']['event_spans']
                value=dict(status='ok',result=result,tasks=tasks,latency_ms=sum(x.get('latency_ms',0) for x in tasks.values()),provider=settings.provider.provider)
            else:value=infer(call,settings,permission,llm_sender)
            value.setdefault('provider',settings.provider.provider)
            return value
        except ProviderFailure as error:return dict(status='unavailable',error=error.code,latency_ms=(perf_counter()-start)*1000,attempts=0,provider='LLM')
        except (ValueError,TypeError):return dict(status='unavailable',error='LLM_CONFIGURATION_INVALID',latency_ms=0,attempts=0,provider='LLM')
    try:
        if method=='rules':result=rules(call)
        elif method=='phase8_rules':result=phase8_rules(call)
        elif method=='ml_final':
            from src.final_engines import predict as final_predict
            result=final_predict(call,env,endpoints) if endpoints is not None else final_predict(call,env)
        elif method=='ml':
            from src.ml_v3 import predict
            path,expected=model_configuration(env)
            if not path.is_file() or not expected:raise ValueError('MODEL_UNAVAILABLE')
            result=predict(call,_load_trusted_model(str(path),expected))
        else:raise ValueError('UNKNOWN_METHOD')
        return dict(status='ok',result=result,latency_ms=(perf_counter()-start)*1000,
                    provider='Local regex' if method in ('rules','phase8_rules') else 'Local Detoxify + NLI' if method=='ml_final' else 'Local TF-IDF')
    except (OSError,ValueError,KeyError,TypeError,ImportError,RuntimeError):
        return dict(status='unavailable',error='MODEL_UNAVAILABLE_OR_INVALID' if method in ('ml','ml_final') else 'DETECTION_FAILED',
                    latency_ms=(perf_counter()-start)*1000,provider='Local')


def evidence_rows(call: list[dict],result: dict,endpoint: str) -> list[dict]:
    ids=set(result.get('evidence',{}).get(endpoint,[]))
    uncertain=set(result.get('events',{}).get('ambiguous',[])) if endpoint=='privacy_violation' else set(result.get('uncertain_events',{}).get(endpoint,[]))
    ids|=uncertain
    return [{'Utterance':i,'Speaker':call[i]['speaker'],'Start (s)':call[i]['stime'],'End (s)':call[i]['etime'],
             'Evidence':'Ambiguous' if i in uncertain else 'Positive','Text':call[i]['text']} for i in sorted(ids)]
