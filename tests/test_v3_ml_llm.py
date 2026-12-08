import json
from copy import deepcopy
import pytest
from src.ml_v3 import training_data,pipeline,predict,select_model
from src.llm_v3 import detect,validate_output
from src.detection_v3 import rules
from tests.test_detection import call
from tests.test_llm import CONFIG
from src.partition import digest


def test_event_specific_eligibility():
    c=call(('Agent','Confirm DOB'),('Customer','3 May 1988'),('Agent','Your outstanding balance is 100'))
    a=rules(c);assert a['labels']['privacy_violation']=='ambiguous'
    rows=[dict(call_id='SYN',partition='development',group_id='SYN-G')]
    p={'SYN':{'annotation':a,'structural_validation':{'passed':True}}}
    for event in ('verification_request','verification_response','financial_disclosure'):
        data=training_data(rows,{'SYN':c},p,event)
        assert data['support']['positive_utterances']==1
    a['uncertain_events']['verification_response']=[1];a['events']['verification_response']=[]
    data=training_data(rows,{'SYN':c},p,'verification_response')
    assert data['support']['uncertain_utterances_excluded']==1
    assert training_data(rows,{'SYN':c},p,'financial_disclosure')['support']['positive_utterances']==1


def test_heldout_targets_forbidden():
    with pytest.raises(ValueError,match='DEVELOPMENT'):
        training_data([{'partition':'test'}],{}, {},'profanity')


def test_fold_vectorizer_and_threshold_control():
    m=pipeline(1.,'balanced');m.fit(['calm welcome','kind hello','abusive idiot','abusive moron'],[0,0,1,1])
    assert 'unseenprivateheldout' not in m.named_steps['features'].transformer_list[0][1].vocabulary_
    assert m.named_steps['classifier'].C==1.
    a={'models':dict(profanity=m,verification_request=None,verification_response=None,verification_completion=None,financial_disclosure=None),'threshold':1.}
    r=predict(call(('Agent','abusive idiot')),a)
    assert r['labels']['agent_profanity']=='absent'
    assert r['labels']['privacy_violation']=='unavailable'


def test_group_cv_reports_missing_training_class_instead_of_faking_score():
    data=dict(texts=['kind greeting','kind hello','abusive insult','abusive threat'],targets=[0,0,1,1],groups=['A','A','B','B'],support={})
    model,report=select_model(data)
    assert model is not None
    assert all(c['macro_f1'] is None for c in report['candidates'])
    assert all(f['status']=='unavailable_training_class' for c in report['candidates'] for f in c['folds'])


def test_llm_v3_same_turn_and_permission():
    c=call(('Agent','Confirm DOB'),('Customer','3 May 1988'),('Agent','Thank you. Your outstanding balance is 100'))
    a=rules(c)
    assert validate_output(a,c)==a
    with pytest.raises(ValueError,match='PERMISSION'):
        detect(c,CONFIG,None,lambda *args:pytest.fail('must not send'))
    permission=dict(owner_authorized=True,deidentification_reviewed=True,provider=CONFIG.provider,model=CONFIG.model,
        base_url=CONFIG.base_url,approved_payload_sha256=[digest(c)],reference='synthetic',approved_by='synthetic')
    r=detect(c,CONFIG,permission,lambda *args:{'choices':[{'message':{'content':json.dumps(a)}}]})
    assert r['labels']['privacy_violation']=='absent'
    bad=deepcopy(a);bad['events']['verification_completion'][0]['acceptance_span']=[0,4]
    with pytest.raises(ValueError):validate_output(bad,c)


@pytest.mark.parametrize('field,value',[('labels',[]),('events',None),('event_spans',{}),('uncertain_events',[])])
def test_llm_v3_malformed_schema(field,value):
    c=call(('Agent','Hello'));a=rules(c);a[field]=value
    with pytest.raises(ValueError):validate_output(a,c)
