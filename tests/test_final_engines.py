from src.final_engines import combine_local
from src.detection_v3 import empty_result
from src.synthetic_challenges import dialogue


def test_selected_toxicity_keeps_speaker_evidence_and_nli_privacy():
    call=dialogue(('Agent','Synthetic first turn.'),('Customer','Synthetic second turn.'))
    nli=empty_result();nli['labels']['privacy_violation']='ambiguous'
    value=combine_local(call,[{'toxicity':.49},{'toxicity':.5}],nli)
    assert value['labels']==dict(agent_profanity='absent',customer_profanity='present',privacy_violation='ambiguous')
    assert value['evidence']['customer_profanity']==[1]


def test_app_selected_split_without_consent_never_sends():
    from src.app_service import run_method
    from src.synthetic_challenges import challenges
    env=dict(LLM_PROVIDER='openrouter',LLM_MODEL='openai/gpt-4.1-mini',LLM_API_KEY='synthetic',LLM_EXTERNAL_ENABLED='true')
    value=run_method(challenges()[0]['call'],'llm_final',env,False)
    assert value['error']=='EXTERNAL_CONSENT_REQUIRED'


def test_selected_split_keeps_successful_task_and_explicit_failed_endpoint(monkeypatch):
    from src.app_service import run_method
    from src.synthetic_challenges import challenges
    import src.llm_final_runtime as runtime
    from src.llm_runtime import ProviderFailure
    def request(call,task,*args):
        if task=='privacy':return dict(status='error',error='OUTPUT_VALIDATION_FAILED',latency_ms=2)
        result=empty_result()
        return dict(status='ok',result=result,latency_ms=1)
    monkeypatch.setattr(runtime,'_request',request)
    env=dict(LLM_PROVIDER='openrouter',LLM_MODEL='openai/gpt-4.1-mini',LLM_API_KEY='synthetic',LLM_EXTERNAL_ENABLED='true')
    result=run_method(challenges()[0]['call'],'llm_final',env,True)
    assert result['result']['labels']['privacy_violation']=='unavailable'
    assert result['result']['labels']['agent_profanity']=='absent'
    assert result['tasks']['privacy']['error']=='OUTPUT_VALIDATION_FAILED'


def test_selected_comparison_widgets_and_evaluation(monkeypatch):
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    import src.final_engines as engines
    monkeypatch.setattr(engines,'predict',lambda call,env,endpoints=None:empty_result())
    monkeypatch.setenv('LLM_EXTERNAL_ENABLED','false')
    app=AppTest.from_file(Path('app.py').resolve(),default_timeout=40).run()
    app.selectbox(key='approach').select('Compare selected Phase 10').run()
    app.button(key='analyze').click().run()
    assert not app.exception
    results=app.session_state['analysis_results']
    assert results['ml_final']['status']=='ok'
    assert results['llm_final']['error']=='EXTERNAL_CONSENT_REQUIRED'
    app.radio(key='evaluation_dataset').set_value('Phase 10 balanced benchmark').run()
    assert not app.exception
