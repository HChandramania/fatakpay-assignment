import pytest
pytest.importorskip('sklearn')
from src.ml import fit_classifier, train, predict
from tests.test_detection import call


def test_single_class_unavailable():
    assert fit_classifier(['ordinary text','more text'],[0,0]) is None


def test_actual_fit_and_unseen_vocabulary():
    m=fit_classifier(['kind welcome','kind hello','abusive idiot','abusive moron'],[0,0,1,1])
    assert m.predict(['kind hello','abusive idiot']).tolist()==[0,1]
    assert 'heldoutuniquesecret' not in m.named_steps['features'].transformer_list[0][1].vocabulary_


def test_no_test_training():
    with pytest.raises(ValueError,match='DEVELOPMENT_TRAIN_ONLY'):
        train([{'partition':'test'}],{}, {})


def test_no_rules_fallback():
    tasks=('agent_profanity','customer_profanity','verification_request','verification_response','verification_completion','financial_disclosure')
    r=predict(call(('Agent','You idiot')),{'models':dict.fromkeys(tasks)})
    assert set(r['labels'].values())=={'unavailable'}
