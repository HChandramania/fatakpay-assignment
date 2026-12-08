from pathlib import Path
from src.deployment_config import runtime_configuration
from src.detection_v3 import empty_result
from src.synthetic_challenges import challenges


def test_secrets_accept_native_toml_scalar_types_and_env_wins():
    env=runtime_configuration({'LLM_EXTERNAL_ENABLED':True,'LLM_MAX_RETRIES':0,
        'LLM_INPUT_USD_PER_MILLION':.4,'APP_PRIVATE_LLM_ENABLED':True,
        'LLM_PERMISSION_FILE':'never-loaded.json'},
        {'LLM_MAX_RETRIES':'1','APP_DEPLOYMENT_PROFILE':'community_cloud'})
    assert env['LLM_EXTERNAL_ENABLED']=='true'
    assert env['LLM_MAX_RETRIES']=='1'
    assert env['LLM_INPUT_USD_PER_MILLION']=='0.4'
    assert env['APP_PRIVATE_LLM_ENABLED']=='false' and 'LLM_PERMISSION_FILE' not in env


def test_requested_privacy_does_not_load_profanity_model(monkeypatch):
    import src.model_resources as resources
    import src.ml_nli_phase10 as nli
    from src.final_engines import predict
    seen=[]
    monkeypatch.setattr(resources,'provision',lambda kind,env:seen.append(kind) or ('cache',))
    monkeypatch.setattr(resources,'nli_model',lambda *args:object())
    monkeypatch.setattr(resources,'toxicity_model',lambda *args:(_ for _ in ()).throw(AssertionError('unused toxicity model')))
    monkeypatch.setattr(nli,'predict',lambda *args:empty_result())
    value=predict(challenges()[0]['call'],{},['privacy_violation'])
    assert seen==['nli']
    assert value['labels']['agent_profanity']=='unavailable'


def test_requested_profanity_does_not_load_privacy_model(monkeypatch):
    import src.model_resources as resources
    from src.final_engines import predict
    class Model:
        def predict(self,texts):return {'toxicity':[.9]*len(texts)}
    seen=[]
    monkeypatch.setattr(resources,'provision',lambda kind,env:seen.append(kind) or ('checkpoint','tokenizer'))
    monkeypatch.setattr(resources,'toxicity_model',lambda *args:Model())
    monkeypatch.setattr(resources,'nli_model',lambda *args:(_ for _ in ()).throw(AssertionError('unused NLI model')))
    value=predict(challenges()[0]['call'],{},['agent_profanity'])
    assert seen==['toxicity']
    assert value['labels']['privacy_violation']=='unavailable'


def test_missing_model_cannot_download_without_authorization(tmp_path,monkeypatch):
    from src.model_resources import provision
    import pytest
    with pytest.raises(ValueError,match='PUBLIC_MODEL_PROVISIONING_DISABLED'):
        provision('toxicity',{'APP_MODEL_CACHE':str(tmp_path)})


def test_selected_frozen_thresholds_unchanged():
    from src.final_engines import NLI_THRESHOLDS
    assert NLI_THRESHOLDS==dict(verification_request=.8,verification_response=.8,
        verification_acceptance=.8,verification_failure=.8,
        customer_specific_financial_disclosure=.65,generic_financial_discussion=.5)


def test_linux_cpu_pin_and_experimental_dependencies_are_separate():
    requirements=Path('requirements.txt').read_text()
    assert 'torch==2.15.0+cpu' in requirements
    assert 'sentence-transformers' not in requirements and 'pytest==' not in requirements
