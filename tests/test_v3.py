from copy import deepcopy
import pytest
from src.detection_v3 import rules,response_label
from src.annotations_v3 import validate_result
from tests.test_detection import call


@pytest.mark.parametrize('text,label',[
    ('Thank you. Your outstanding balance is 100.','absent'),
    ('Identity verified. Your outstanding balance is 100.','absent'),
    ('Your outstanding balance is 100. Thank you.','present'),
    ('Your outstanding balance is 100.','ambiguous')])
def test_v3_ordering(text,label):
    c=call(('Agent','Please confirm DOB'),('Customer','3 May 1988'),('Agent',text))
    r=rules(c)
    assert r['labels']['privacy_violation']==label
    assert validate_result(r,c)==[]


def test_short_city_and_no_unrelated_completion():
    for response,label in [('Sampletown','absent'),('I am eating lunch.','present'),('Maybe Sampletown','ambiguous')]:
        c=call(('Agent','Please confirm registered address city'),('Customer',response),('Agent','Thank you. Your outstanding balance is 100'))
        r=rules(c)
        assert r['labels']['privacy_violation']==label
        assert validate_result(r,c)==[]


def test_thanks_without_identity_never_verifies():
    r=rules(call(('Agent','Hello'),('Customer','Hello'),('Agent','Thank you. Your outstanding balance is 100')))
    assert not r['events']['verification_completion']
    assert r['labels']['privacy_violation']=='present'


def test_late_verification_preserves_violation():
    r=rules(call(('Agent','Your payment failed.'),('Agent','Confirm DOB'),('Customer','3 May 1988'),('Agent','Thank you. Your outstanding balance is 100')))
    assert r['evidence']['privacy_violation']==[0]


def test_no_fd_and_request_plus_fd():
    r=rules(call(('Agent','Confirm DOB'),('Customer','3 May 1988'),('Agent','We should continue later.')))
    assert r['labels']['privacy_violation']=='absent'
    r=rules(call(('Agent','Please confirm DOB. Your outstanding balance is 100.')))
    assert r['labels']['privacy_violation']=='present'


def test_refusal_contradiction_category_and_intent():
    for first in ('We need to verify your identity.','Am I speaking with Sample?','This is about your loan.'):
        r=rules(call(('Agent',first)))
        assert not r['events']['verification_request'] and not r['events']['financial_disclosure']
    r=rules(call(('Agent','Confirm DOB'),('Customer','I refuse'),('Agent','Thank you. Your payment failed')))
    assert not r['events']['verification_completion']
    assert r['labels']['privacy_violation']=='present'
    r=rules(call(('Agent','Confirm DOB'),('Customer','3 May 1988'),('Agent','Not verified. Your payment failed.')))
    assert not r['events']['verification_completion']
    assert r['labels']['privacy_violation']=='present'


def test_threat_and_nonabusive_objection():
    assert rules(call(('Agent','I will hurt you.')))['labels']['agent_profanity']=='present'
    assert rules(call(('Customer','I refuse to pay and object to this behaviour.')))['labels']['customer_profanity']=='absent'


def test_v3_validator_rejects_fabricated_spans_and_order():
    c=call(('Agent','Confirm DOB'),('Customer','3 May 1988'),('Agent','Thank you. Your outstanding balance is 100'))
    r=rules(c);bad=deepcopy(r);bad['events']['verification_completion'][0]['acceptance_span']=[0,999]
    assert validate_result(bad,c)
    bad=deepcopy(r);bad['labels']['privacy_violation']='present';bad['evidence']['privacy_violation']=[2]
    assert validate_result(bad,c)


def test_identifier_request_does_not_disclose_unknown_value():
    c=call(('Agent','Please provide your account number.'))
    r=rules(c)
    assert r['events']['verification_request']==[0]
    assert not r['events']['financial_disclosure']
    assert validate_result(r,c)==[]


def test_same_turn_multiple_disclosures_retains_early_one():
    c=call(('Agent','Confirm DOB'),('Customer','3 May 1988'),('Agent','Your outstanding balance is 100. Thank you. Your payment failed.'))
    r=rules(c)
    assert r['labels']['privacy_violation']=='present' and r['evidence']['privacy_violation']==[2]
    assert len(r['event_spans']['financial_disclosure'])==2
    assert validate_result(r,c)==[]


@pytest.mark.parametrize('text,endpoint,expected',[
    ('This is fucking ridiculous.','agent_profanity','present'),
    ('You are a piece of trash.','customer_profanity','present'),
    ('F u c k this process.','customer_profanity','present'),
    ('I am frustrated and refuse to pay.','customer_profanity','absent'),
])
def test_phase8_profanity_hard_cases(text,endpoint,expected):
    from src.detection_phase8 import rules as phase8_rules
    speaker='Customer' if endpoint=='customer_profanity' else 'Agent'
    r=phase8_rules(call((speaker,text)))
    assert r['labels'][endpoint]==expected


def test_phase8_privacy_disclosure_and_category_boundaries():
    from src.detection_phase8 import rules as phase8_rules
    early=phase8_rules(call(('Agent','Your outstanding principal is 900.')))
    assert early['labels']['privacy_violation']=='present'
    category=phase8_rules(call(('Agent','I am calling about credit card options.')))
    assert category['labels']['privacy_violation']=='absent'
