from copy import deepcopy
import pytest
from src.detection import rules
from src.weak_supervision import template


def call(*turns):
    return [dict(speaker=s, text=t, stime=i*2, etime=i*2+1) for i, (s,t) in enumerate(turns)]


@pytest.mark.parametrize('text', ['I refuse to pay', 'Your service frustrates me', 'I object to this loan'])
def test_objections(text):
    assert rules(call(('Customer',text)))['labels']['customer_profanity'] == 'absent'


def test_speakers():
    result=rules(call(('Agent','You idiot'),('Customer','This is bullshit')))
    assert result['evidence']['agent_profanity']==[0]
    assert result['evidence']['customer_profanity']==[1]


def test_name_and_category():
    r=rules(call(('Agent','Am I speaking with Example?'),('Customer','Yes'),('Agent','This is about a loan')))
    assert not r['events']['verification_request']
    assert r['labels']['privacy_violation']=='absent'


def test_later_verification_cannot_erase():
    r=rules(call(('Agent','Your outstanding balance is 100'),('Agent','Confirm date of birth'),('Customer','1 January 1990'),('Agent','Thank you'),('Agent','Your payment failed')))
    assert r['evidence']['privacy_violation']==[0]
    assert r['events']['verification_completion']==[{'request_id':1,'response_id':2,'completion_id':3}]


def test_same_turn_ambiguous():
    r=rules(call(('Agent','Confirm your DOB'),('Customer','1 January 1990'),('Agent','Thank you, your outstanding balance is 100')))
    assert r['labels']['privacy_violation']=='ambiguous'


def test_unresolved_response():
    r=rules(call(('Agent','Confirm DOB'),('Customer','Yes'),('Agent','Your payment failed')))
    assert r['labels']['privacy_violation']=='ambiguous'


def test_intent_is_not_request():
    assert not rules(call(('Agent','I will verify your identity')))['events']['verification_request']


def test_template_preserves_semantics():
    a=call(('Agent','Your payment failed for 100'))
    b=call(('Agent','Your payment succeeded for 200'))
    assert template(a)!=template(b)
    c=deepcopy(a); c[0]['speaker']='Customer'
    assert template(a)!=template(c)
