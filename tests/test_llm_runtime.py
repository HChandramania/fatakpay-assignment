import json
from dataclasses import replace
from io import BytesIO
from urllib.error import HTTPError
import pytest
import src.llm_runtime as runtime
from src.llm_runtime import Settings,ProviderFailure,smoke,infer,validate,response_schema,complete
from src.detection_v3 import rules
from src.partition import digest
from tests.test_detection import call


ENV=dict(LLM_PROVIDER='groq',GROQ_API_KEY='synthetic-secret-never-log',GROQ_MODEL='synthetic-test-model',LLM_EXTERNAL_ENABLED='true')


def response(value):
    return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps(value)}}],
            'usage':{'prompt_tokens':100,'completion_tokens':20,'total_tokens':120}}


def annotated(c):
    value=rules(c)
    value['explanations']={e:dict(utterance_ids=value['evidence'][e],text='Conclusion grounded in referenced utterances.' if value['evidence'][e] else 'No positive evidence detected.') for e in runtime.ENDPOINTS}
    return value


def permission(c,settings):
    return dict(owner_authorized=True,deidentification_reviewed=True,provider=settings.provider.provider,
        model=settings.provider.model,base_url=settings.provider.base_url,approved_payload_sha256=[digest(c)],
        reference='synthetic-test-only',approved_by='synthetic')


def test_env_aliases_secret_repr_and_missing_creds():
    settings=Settings.from_env(ENV)
    assert settings.provider.model=='synthetic-test-model'
    assert ENV['GROQ_API_KEY'] not in repr(settings)
    def forbidden(*a):pytest.fail('must not call network')
    r=smoke(Settings.from_env({}),forbidden)
    assert r['error']=='MISSING_CREDENTIALS_OR_MODEL' and r['attempts']==0
    assert Settings.from_env(dict(ENV,LLM_BASE_URL='')).provider.base_url==runtime.BASES['groq']


@pytest.mark.parametrize('key,value',[('LLM_TIMEOUT_SECONDS','nan'),('LLM_TIMEOUT_SECONDS','100'),('LLM_MAX_RETRIES','3'),('LLM_INPUT_USD_PER_MILLION','-1')])
def test_environment_bounds(key,value):
    with pytest.raises(ValueError):Settings.from_env(dict(ENV,**{key:value}))


def test_strict_schema_has_required_objects():
    def visit(node):
        if isinstance(node,dict):
            if node.get('type')=='object':
                assert node['additionalProperties'] is False
                assert set(node['required'])==set(node['properties'])
            for value in node.values():visit(value)
        elif isinstance(node,list):
            for value in node:visit(value)
    visit(response_schema())


def test_model_smoke_uses_actual_config_and_strict_mechanism():
    settings=Settings.from_env(ENV);seen=[]
    def transport(s,method,path,body=None):
        seen.append((method,path))
        if method=='GET':return {'data':[{'id':s.provider.model}]}
        assert body['model']==s.provider.model and body['response_format']['json_schema']['strict'] is True
        return response({'ready':True})
    r=smoke(settings,transport)
    assert r['status']=='ok' and r['usage']['total_tokens']==120
    assert seen==[('GET','/models'),('POST','/chat/completions')]


def test_unknown_model_or_bad_smoke_cannot_claim_support():
    settings=Settings.from_env(ENV)
    assert smoke(settings,lambda *a:{'data':[]})['status']=='unavailable'
    def transport(s,method,path,body=None):
        return {'data':[{'id':s.provider.model}]} if method=='GET' else response({'ready':1})
    assert smoke(settings,transport)['error']=='STRUCTURED_SMOKE_INVALID'


def test_bounded_retry_no_fallback(monkeypatch):
    monkeypatch.setattr(runtime,'sleep',lambda *a:None)
    settings=Settings.from_env(dict(ENV,LLM_MAX_RETRIES='2'));attempts=[]
    def fail(*args):
        attempts.append(1);raise ProviderFailure('RATE_LIMITED',True)
    with pytest.raises(ProviderFailure) as exc:complete(settings,{},fail)
    assert len(attempts)==3 and exc.value.attempts==3


def test_auth_failure_not_retried(monkeypatch):
    attempts=[]
    def fail(*args):attempts.append(1);raise ProviderFailure('AUTHENTICATION_FAILED')
    r=smoke(Settings.from_env(ENV),fail)
    assert r['error']=='AUTHENTICATION_FAILED' and len(attempts)==1


def test_permission_gate_and_successful_explanations():
    c=call(('Agent','Your outstanding balance is 240.'));settings=Settings.from_env(ENV)
    def forbidden(*args):pytest.fail('unapproved call must not be sent')
    assert infer(c,settings,None,forbidden)['status']=='error'
    r=infer(c,settings,permission(c,settings),lambda *args:response(annotated(c)))
    assert r['status']=='ok' and r['result']['labels']['privacy_violation']=='present'
    assert r['result']['explanations']['privacy_violation']['utterance_ids']==[0]


def test_invalid_evidence_no_negative_fallback_and_usage_retained():
    c=call(('Agent','Your outstanding balance is 240.'));settings=Settings.from_env(dict(ENV,LLM_MAX_RETRIES='0',LLM_INPUT_USD_PER_MILLION='1',LLM_OUTPUT_USD_PER_MILLION='2'))
    value=annotated(c);value['explanations']['privacy_violation']['utterance_ids']=[999]
    r=infer(c,settings,permission(c,settings),lambda *args:response(value))
    assert r['status']=='error' and 'result' not in r
    assert r['usage']['total_tokens']==120 and r['estimated_cost_usd']==pytest.approx(.00014)


def test_explanation_speaker_and_missing_support_rejected():
    c=call(('Customer','You are an idiot.'),('Agent','Hello.'));value=annotated(c)
    value['explanations']['customer_profanity']['utterance_ids']=[1]
    with pytest.raises(ValueError):validate(value,c)
    value=annotated(c);value['explanations']['customer_profanity']['utterance_ids']=[]
    with pytest.raises(ValueError):validate(value,c)


def test_malformed_truncated_response_and_timeout_are_explicit(monkeypatch):
    monkeypatch.setattr(runtime,'sleep',lambda *a:None)
    c=call(('Agent','Hello.'));settings=Settings.from_env(ENV)
    for reply in ({'choices':[]},{'choices':[{'finish_reason':'length','message':{'content':'{}'}}]}):
        assert infer(c,settings,permission(c,settings),lambda *a:reply)['status']!='ok'
    def timeout(*args):raise ProviderFailure('CONNECTION_OR_TIMEOUT',True)
    r=infer(c,settings,permission(c,settings),timeout)
    assert r['status']=='unavailable' and r['attempts']==2


def test_openrouter_metadata_requires_structured_outputs():
    settings=Settings.from_env(dict(LLM_PROVIDER='openrouter',OPENROUTER_API_KEY='synthetic',OPENROUTER_MODEL='org/synthetic',LLM_EXTERNAL_ENABLED='true'))
    r=smoke(settings,lambda s,*args:{'data':{'id':s.provider.model,'supported_parameters':['temperature']}})
    assert r['error']=='MODEL_STRUCTURED_OUTPUTS_NOT_ADVERTISED'


def test_openrouter_model_smoke_uses_small_single_model_endpoint():
    settings=Settings.from_env(dict(LLM_PROVIDER='openrouter',OPENROUTER_API_KEY='synthetic',
        OPENROUTER_MODEL='org/synthetic-model',LLM_EXTERNAL_ENABLED='true'))
    seen=[]
    def transport(s,method,path,body=None):
        seen.append((method,path))
        if method=='GET':
            return {'data':{'id':s.provider.model,'supported_parameters':['structured_outputs']}}
        return response({'ready':True})
    result=smoke(settings,transport)
    assert result['status']=='ok'
    assert seen==[('GET','/model/org/synthetic-model'),('POST','/chat/completions')]


def test_http_failure_never_exposes_secret_or_body(monkeypatch):
    settings=Settings.from_env(ENV)
    class BadOpener:
        def open(self,request,timeout):
            raise HTTPError(request.full_url,401,'synthetic-secret-never-log',{},BytesIO(b'private provider body'))
    monkeypatch.setattr(runtime,'build_opener',lambda *args:BadOpener())
    with pytest.raises(ProviderFailure) as exc:runtime.request_json(settings,'GET','/models')
    assert str(exc.value)=='AUTHENTICATION_FAILED'
    assert 'synthetic-secret-never-log' not in str(exc.value)
    assert 'private provider body' not in str(exc.value)


def test_exact_quote_grounding_rejects_invented_or_repeated_evidence():
    c=call(('Agent','Thank you. Your payment failed.'))
    v={'event_spans':{'financial_disclosure':[{'utterance_id':0,'quote':'Your payment failed.'}]},'events':{'verification_completion':[]}}
    r=runtime.ground_quotes(v,c)
    assert r['event_spans']['financial_disclosure'][0]=={'utterance_id':0,'start':11,'end':31}
    v['event_spans']['financial_disclosure'][0]['quote']='invented statement'
    with pytest.raises(ValueError):runtime.ground_quotes(v,c)
