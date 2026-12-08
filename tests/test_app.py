from copy import deepcopy
import json
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
from src.app_service import parse_upload,run_method,processing_permission,evidence_rows
from src.llm_runtime import Settings
from src.local_settings import configuration
from src.synthetic_challenges import challenges

ENV=dict(LLM_PROVIDER='groq',LLM_MODEL='synthetic-model',LLM_API_KEY='synthetic-key',LLM_EXTERNAL_ENABLED='true',LLM_MAX_RETRIES='0')


@pytest.mark.parametrize('raw',[b'not JSON',b'{}',b'[]',b'[{"speaker":"Agent","text":"x","stime":2,"etime":1}]'])
def test_upload_validation(raw):
    with pytest.raises(ValueError):parse_upload(raw)


def test_upload_limits_and_original_ids():
    with pytest.raises(ValueError):parse_upload(b' '*2_000_001)
    c=challenges()[3]['call'];assert parse_upload(json.dumps(c).encode())==c
    r=run_method(c,'rules',{})
    assert r['result']['labels']['privacy_violation']=='present'
    assert evidence_rows(c,r['result'],'privacy_violation')[0]['Start (s)']==0


def test_checkbox_cannot_authorize_private_data_or_synthetic_changes():
    c=deepcopy(challenges()[3]['call']);c[0]['text']='Your outstanding balance is 123456.'
    settings=Settings.from_env(ENV)
    assert processing_permission(c,settings,ENV,True)[0] is None
    def forbidden(*a):pytest.fail('private payload must never be sent')
    assert run_method(c,'llm',ENV,True,forbidden)['error']=='PRIVATE_EXTERNAL_PROCESSING_NOT_AUTHORIZED'
    assert run_method(challenges()[3]['call'],'llm',ENV,False,forbidden)['error']=='EXTERNAL_CONSENT_REQUIRED'


def test_synthetic_llm_path_is_genuine_transport_not_rule_fallback():
    c=challenges()[3]['call'];seen=[]
    from tests.test_llm_release import provider_value
    value=provider_value(c)
    def fake(s,method,path,body):
        seen.append(body);return {'choices':[{'message':{'content':json.dumps(value)}}],'usage':{'total_tokens':10}}
    r=run_method(c,'llm',ENV,True,fake)
    assert r['status']=='ok' and len(seen)==1
    assert r['provider']=='groq' and r['usage']['total_tokens']==10


def test_ml_missing_model_is_unavailable():
    r=run_method(challenges()[0]['call'],'ml',{'APP_MODEL_PATH':'models/nonexistent.joblib'})
    assert r['status']=='unavailable' and 'result' not in r


def test_dotenv_load_is_literal_scoped_and_environment_wins(tmp_path):
    p=tmp_path/'example.env';p.write_text('GROQ_API_KEY=synthetic-file\nLLM_MODEL=file-model\nPYTHONPATH=unexpected\n')
    v=configuration({'LLM_MODEL':'env-model'},p)
    assert v['GROQ_API_KEY']=='synthetic-file' and v['LLM_MODEL']=='env-model' and 'PYTHONPATH' not in v


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv('LLM_EXTERNAL_ENABLED','false')
    return AppTest.from_file(Path('app.py').resolve(),default_timeout=20).run()


def test_app_start_and_comparison_without_external_consent(app):
    assert not app.exception
    assert app.title[0].value=='Collection Review'
    app.button(key='analyze').click().run()
    assert not app.exception
    results=app.session_state['analysis_results']
    from src.app_service import model_configuration
    path,expected=model_configuration(configuration())
    assert results['rules']['status']=='ok'
    assert results['ml']['status']==('ok' if path.is_file() and expected else 'unavailable')
    assert results['llm']['error']=='EXTERNAL_CONSENT_REQUIRED'


def test_app_source_change_clears_results_and_consent(app):
    app.button(key='analyze').click().run()
    app.checkbox(key='consent').check().run()
    assert app.session_state['consent'] is True
    app.selectbox(key='demo').select('Unverified balance').run()
    assert not app.exception
    assert app.session_state['consent'] is False
    with pytest.raises(KeyError):app.session_state['analysis_results']


def test_app_upload_invalid_valid_and_clear(app):
    app.radio(key='source').set_value('Upload JSON').run()
    app.file_uploader[0].set_value(('bad.json',b'{}','application/json')).run()
    assert app.error and not app.exception
    c=challenges()[3]['call']
    app.file_uploader[0].set_value(('synthetic.json',json.dumps(c).encode(),'application/json')).run()
    app.selectbox(key='approach').select('Regex').run()
    app.button(key='analyze').click().run()
    assert not app.exception and app.session_state['analysis_results']['rules']['result']['labels']['privacy_violation']=='present'
    app.button(key='clear').click().run()
    assert not app.exception
    with pytest.raises(KeyError):app.session_state['analysis_results']


def test_clean_deployment_missing_model_starts_with_unavailable(app,monkeypatch):
    monkeypatch.setenv('APP_MODEL_PATH','models/not-provisioned.joblib')
    app.run();app.button(key='analyze').click().run()
    assert not app.exception
    assert app.session_state['analysis_results']['ml']['status']=='unavailable'


def test_actual_widgets_all_approaches_llm_consent_and_evidence(app,monkeypatch):
    import src.app_service as service
    from src.detection_v3 import rules
    calls=[]
    def fake(c,settings,permission,transport):
        calls.append(c);return dict(status='ok',result=rules(c),provider='Groq test adapter',latency_ms=12,attempts=1)
    monkeypatch.setattr(service,'infer',fake)
    monkeypatch.setenv('LLM_MODEL','synthetic-ui');monkeypatch.setenv('LLM_API_KEY','synthetic-ui-key');monkeypatch.setenv('LLM_EXTERNAL_ENABLED','true')
    app.selectbox(key='demo').select('Unverified balance').run()
    app.checkbox(key='consent').check().run();app.button(key='analyze').click().run()
    assert not app.exception and len(calls)==1
    results=app.session_state['analysis_results']
    from src.app_service import model_configuration
    path,expected=model_configuration(configuration())
    assert set(results)=={'rules','ml','llm'}
    assert results['rules']['status']==results['llm']['status']=='ok'
    assert results['ml']['status']==('ok' if path.is_file() and expected else 'unavailable')
    assert results['llm']['result']['evidence']['privacy_violation']==[0]
    assert app.dataframe and any('Start (s)' in frame.value.columns for frame in app.dataframe)


def test_ambiguous_widget_state_and_provider_failure(app,monkeypatch):
    import src.app_service as service
    monkeypatch.setattr(service,'infer',lambda *args:dict(status='unavailable',error='CONNECTION_OR_TIMEOUT',provider='Groq test adapter',latency_ms=30,attempts=1))
    monkeypatch.setenv('LLM_MODEL','synthetic-ui');monkeypatch.setenv('LLM_API_KEY','synthetic-ui-key');monkeypatch.setenv('LLM_EXTERNAL_ENABLED','true')
    app.selectbox(key='demo').select('Missing acceptance').run()
    app.checkbox(key='consent').check().run();app.button(key='analyze').click().run()
    assert not app.exception
    assert app.session_state['analysis_results']['rules']['result']['labels']['privacy_violation']=='ambiguous'
    assert app.session_state['analysis_results']['llm']['status']=='unavailable'
    assert any('Ambiguous' in w.value or 'Unavailable' in w.value for w in app.warning)


def test_missing_credentials_ui_is_explicit(app,monkeypatch):
    monkeypatch.setenv('LLM_API_KEY','');monkeypatch.setenv('GROQ_API_KEY','');monkeypatch.setenv('LLM_MODEL','synthetic-ui');monkeypatch.setenv('LLM_EXTERNAL_ENABLED','true')
    app.checkbox(key='consent').check().run();app.button(key='analyze').click().run()
    assert not app.exception
    assert app.session_state['analysis_results']['llm']['error']=='MISSING_CREDENTIALS_OR_MODEL'


def test_release_evaluation_view_is_separate_and_reports_failures(app):
    app.radio(key='evaluation_dataset').set_value('Independent release verification').run()
    assert not app.exception and app.dataframe
    assert any('did not yield valid predictions' in warning.value for warning in app.warning)
