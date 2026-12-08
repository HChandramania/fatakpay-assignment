"""Train-only TF-IDF utterance classifiers; explicit unsupported targets."""
from __future__ import annotations

from collections import Counter
from src.detection import ENDPOINTS, aggregate
from src.audit import validate_call

EVENTS = ('verification_request', 'verification_response', 'verification_completion', 'financial_disclosure')


def fit_classifier(texts: list[str], targets: list[int]):
    from sklearn.pipeline import Pipeline, FeatureUnion
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    if len(set(targets)) < 2:
        return None
    model = Pipeline([
        ('features', FeatureUnion([
            ('words', TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            ('chars', TfidfVectorizer(analyzer='char', ngram_range=(3, 5), sublinear_tf=True))])),
        ('classifier', LogisticRegression(class_weight='balanced', random_state=20261207, max_iter=1000))])
    model.fit(texts, targets)
    return model


def train(rows: list[dict], calls: dict, proposals: dict) -> dict:
    if any(r['partition'] != 'development' for r in rows):
        raise ValueError('DEVELOPMENT_TRAIN_ONLY')
    models, support = {}, {}
    for task in (*ENDPOINTS[:2], *EVENTS):
        texts, targets = [], []
        for row in rows:
            p = proposals[row['call_id']]
            if not p['structural_validation']['passed']:
                continue
            a = p['annotation']
            endpoint = task if task in ENDPOINTS else 'privacy_violation'
            if a['labels'][endpoint] not in ('present', 'absent'):
                continue
            positive = a['evidence'][task] if task in ENDPOINTS else a['events'][task]
            if task == 'verification_completion':
                positive = [v['completion_id'] for v in positive]
            role = 'Customer' if task in ('customer_profanity', 'verification_response') else 'Agent'
            for i, u in enumerate(calls[row['call_id']]):
                if u['speaker'] == role:
                    texts.append(u['text'])
                    targets.append(int(i in positive))
        support[task] = {'negative': targets.count(0), 'positive': targets.count(1)}
        models[task] = fit_classifier(texts, targets)
    return {'models': models, 'support': support, 'threshold': 0.5,
            'training_call_ids': [r['call_id'] for r in rows],
            'provenance': 'validated unreviewed weak development labels; no independent gold',
            'development_cv': 'not performed; fixed baseline, no tuning; weak-label agreement is not independent accuracy'}


def predict(call: list[dict], artifact: dict) -> dict:
    if validate_call(call):
        raise ValueError('INVALID_CALL')
    models = artifact['models']
    positives, unavailable = {}, []
    for task, model in models.items():
        if model is None:
            unavailable.append(task)
            positives[task] = []
            continue
        role = 'Customer' if task in ('customer_profanity', 'verification_response') else 'Agent'
        ids = [i for i,u in enumerate(call) if u['speaker'] == role]
        values = model.predict([call[i]['text'] for i in ids]) if ids else []
        positives[task] = [i for i,v in zip(ids, values) if v == 1]
    events = {k: positives[k] for k in EVENTS if k != 'verification_completion'}
    events.update(verification_completion=[], ambiguous=[])
    for c in positives['verification_completion']:
        candidates = [(q,r) for q in positives['verification_request'] for r in positives['verification_response']
                      if q < r < c and call[q]['etime'] <= call[r]['stime'] and call[r]['etime'] <= call[c]['stime']]
        if candidates:
            q,r=max(candidates, key=lambda pair: (pair[1],pair[0]))
            events['verification_completion'].append(dict(request_id=q,response_id=r,completion_id=c))
        else:
            events['ambiguous'].append(c)
    # A predicted response without acceptance cannot establish verified identity.
    for r in positives['verification_response']:
        if not any(t['response_id'] == r for t in events['verification_completion']):
            events['ambiguous'].extend(d for d in positives['financial_disclosure'] if d > r)
    result = aggregate(call, events, {e: positives[e] for e in ENDPOINTS[:2]})
    for task in unavailable:
        result['labels'][task if task in ENDPOINTS else 'privacy_violation'] = 'unavailable'
    result['unavailable_targets'] = unavailable
    return result
