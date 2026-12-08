from src.phase8_benchmark import challenges
from src.detection_phase8 import rules
from src.annotations_v3 import validate_result


def test_phase8_benchmark_is_separate_frozen_shape():
    cases=challenges()
    assert len(cases)>=60
    assert {c['partition'] for c in cases}=={'development','evaluation'}
    assert len({c['case_id'] for c in cases})==len(cases)
    for case in cases:
        assert set(case['labels'])=={'agent_profanity','customer_profanity','privacy_violation'}
        assert validate_result(rules(case['call']),case['call'])==[]


def test_phase8_rules_cover_hard_privacy_ordering():
    cases={c['case_id']:c for c in challenges()}
    early=rules(cases['disclosure-before-verification']['call'])
    assert early['labels']['privacy_violation']=='present'
    verified=rules(cases['verified-before-disclosure']['call'])
    assert verified['labels']['privacy_violation']=='absent'
