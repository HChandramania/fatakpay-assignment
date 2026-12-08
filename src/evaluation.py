"""Binary endpoint accounting with explicit exclusions and abstentions."""
from collections import Counter


def metrics(
    truth: list[str],
    predicted: list[str],
    statuses: list[str] | None = None,
) -> dict:
    if len(truth)!=len(predicted):
        raise ValueError('METRIC_LENGTH_MISMATCH')
    if statuses is not None and len(statuses)!=len(truth):
        raise ValueError('METRIC_STATUS_LENGTH_MISMATCH')
    support=Counter(truth)
    pairs=[(t,p) for t,p in zip(truth,predicted) if t in ('present','absent') and p in ('present','absent')]
    tp=sum(t=='present' and p=='present' for t,p in pairs)
    tn=sum(t=='absent' and p=='absent' for t,p in pairs)
    fp=sum(t=='absent' and p=='present' for t,p in pairs)
    fn=sum(t=='present' and p=='absent' for t,p in pairs)
    eligible=sum(t in ('present','absent') for t in truth)
    n=len(pairs)
    positive_support=support['present']
    outcomes=Counter()
    if statuses is not None:
        outcomes.update(
            status for truth_value, status in zip(truth, statuses)
            if truth_value in ('present','absent')
        )
    else:
        outcomes.update(
            'prediction_'+str(prediction)
            for truth_value, prediction in zip(truth, predicted)
            if truth_value in ('present','absent') and prediction not in ('present','absent')
        )
    return {
        'test_support':{k:support[k] for k in ('present','absent','ambiguous','unlabeled','invalid')},
        'eligible':eligible,
        'scored':n,
        'coverage':n/eligible if eligible else None,
        'abstained_or_unavailable':eligible-n,
        'abstentions':sum(
            truth_value in ('present','absent')
            and (prediction == 'ambiguous' or status in ('abstention','ambiguous'))
            for truth_value, prediction, status in zip(
                truth, predicted, statuses if statuses is not None else [None] * len(truth)
            )
        ),
        'unavailable':sum(
            truth_value in ('present','absent')
            and (prediction == 'unavailable' or status == 'unavailable')
            for truth_value, prediction, status in zip(
                truth, predicted, statuses if statuses is not None else [None] * len(truth)
            )
        ),
        'provider_failures':outcomes['provider_failure']+outcomes['provider_error'],
        'validation_failures':outcomes['validation_failure'],
        'provider_errors':outcomes['provider_error'],
        'tp':tp,'tn':tn,'fp':fp,'fn':fn,
        'accuracy':(tp+tn)/n if n else None,
        'precision':tp/(tp+fp) if tp+fp else None,
        'recall':tp/(tp+fn) if tp+fn else None,
        'conditional_f1':(2*tp/(2*tp+fp+fn)) if 2*tp+fp+fn else None,
        'f1':(2*tp/(2*tp+fp+fn)) if 2*tp+fp+fn else None,
        'end_to_end_positive_detection_rate':tp/positive_support if positive_support else None,
        'positive_support':positive_support,
        'scored_positive_support':tp+fn,
        'unscored_positive_support':positive_support-tp-fn,
        'positive_prediction_coverage':(tp+fn)/positive_support if positive_support else None,
        'both_classes_scored':any(t=='present' for t,p in pairs) and any(t=='absent' for t,p in pairs),
    }
