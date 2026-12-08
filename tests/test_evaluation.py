from src.evaluation import metrics


def test_metrics_and_abstentions():
    m=metrics(['present','absent','present','absent','ambiguous','present'],['present','present','absent','absent','absent','unavailable'])
    assert [m[k] for k in ('tp','tn','fp','fn')]==[1,1,1,1]
    assert m['accuracy']==.5 and m['f1']==.5
    assert m['eligible']==5 and m['scored']==4 and m['abstained_or_unavailable']==1


def test_undefined_metrics():
    m=metrics(['absent'],['absent'])
    assert m['recall'] is None and m['precision'] is None and m['f1'] is None
    assert m['both_classes_scored'] is False


def test_zero_true_positives_with_false_negative_has_zero_f1():
    m=metrics(['present'],['absent'])
    assert m['precision'] is None
    assert m['recall']==0
    assert m['f1']==0
    assert m['conditional_f1']==0
    assert m['end_to_end_positive_detection_rate']==0


def test_unavailable_positive_is_not_false_negative_but_reduces_end_to_end_rate():
    m=metrics(['present','present'],['present','unavailable'])
    assert [m[k] for k in ('tp','fn')]==[1,0]
    assert m['recall']==1
    assert m['end_to_end_positive_detection_rate']==.5
    assert m['unscored_positive_support']==1
    assert m['coverage']==.5


def test_failure_categories_are_separate():
    m=metrics(
        ['present','present','absent','absent'],
        ['unavailable','error','ambiguous','absent'],
        ['provider_failure','validation_failure','abstention','success'],
    )
    assert m['provider_failures']==1
    assert m['validation_failures']==1
    assert m['abstentions']==1
    assert m['unscored_positive_support']==2


def test_provider_errors_and_model_abstentions_are_explicit():
    m=metrics(
        ['present','absent'],
        ['unavailable','ambiguous'],
        ['provider_error','success'],
    )
    assert m['provider_failures']==1
    assert m['provider_errors']==1
    assert m['unavailable']==1
    assert m['abstentions']==1
