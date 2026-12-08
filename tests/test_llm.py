from dataclasses import replace
import json
import pytest
from src.llm import detect,validate_output
from src.provider_config import ProviderConfig
from src.partition import digest
from src.detection import rules


CALL=[dict(speaker='Agent',text='Your outstanding balance is 100',stime=0,etime=1)]
CONFIG=ProviderConfig('groq','synthetic-model','https://api.groq.com/openai/v1','synthetic-key',True)
PERMISSION=dict(owner_authorized=True,deidentification_reviewed=True,provider='groq',model='synthetic-model',
    base_url=CONFIG.base_url,approved_payload_sha256=[digest(CALL)],reference='synthetic-test',approved_by='test')


def test_gate_before_sender():
    def sender(*args):
        pytest.fail('Unauthorized network attempt')
    with pytest.raises(ValueError,match='PERMISSION'):
        detect(CALL,CONFIG,None,sender)


def test_exact_payload_gate():
    with pytest.raises(ValueError,match='PERMISSION'):
        detect([dict(CALL[0],text='changed')],CONFIG,PERMISSION)


def test_mock_transport_and_evidence():
    def sender(*args):
        return {'choices':[{'message':{'content':json.dumps(rules(CALL))}}]}
    assert detect(CALL,CONFIG,PERMISSION,sender)['labels']['privacy_violation']=='present'


def test_bad_index():
    value=rules(CALL);value['evidence']['privacy_violation']=[99]
    with pytest.raises(ValueError,match='EVIDENCE'):
        validate_output(value,CALL)


def test_malformed_json():
    with pytest.raises(ValueError,match='RESPONSE_INVALID'):
        detect(CALL,CONFIG,PERMISSION,lambda *a:{'choices':[{'message':{'content':'invalid'}}]})


def test_labels_must_be_object():
    with pytest.raises(ValueError,match='LABEL_INVALID'):
        validate_output({'labels':[], 'evidence':{}, 'events':{}},CALL)


def test_disabled_and_wrong_destination():
    for cfg in (replace(CONFIG,external_enabled=False),replace(CONFIG,base_url='https://example.com')):
        with pytest.raises(ValueError):
            detect(CALL,cfg,PERMISSION)


def test_timeout_propagates_without_fallback():
    def fail(*args):
        raise ValueError('LLM_TRANSPORT_FAILED')
    with pytest.raises(ValueError,match='TRANSPORT_FAILED'):
        detect(CALL,CONFIG,PERMISSION,fail)
