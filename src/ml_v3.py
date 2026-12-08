"""Event-specific weak supervision and fold-local TF-IDF model selection."""
from __future__ import annotations
from collections import Counter
import re
import unicodedata
import numpy as np
from sklearn.pipeline import Pipeline,FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.metrics import f1_score,confusion_matrix
from src.audit import validate_call
from src.detection_v3 import empty_result,aggregate,span,EXPLICIT,CONTEXTUAL,CONTRADICTION,financial_spans,response_label

TASKS=('profanity','verification_request','verification_response','verification_completion','financial_disclosure')


def normalize(text: str) -> str:
    return re.sub(r'\d+', ' number ',unicodedata.normalize('NFKC',text).casefold())


def input_text(call: list[dict], i: int, task: str) -> str:
    if task=='profanity':return normalize(call[i]['text'])
    # Event models need dialogue context; the context does not contain annotation targets.
    return ' '.join(f"{u['speaker']} turn {j-i}: {normalize(u['text'])}" for j,u in enumerate(call[max(0,i-2):i+1],start=max(0,i-2)))


def pipeline(c: float, weight: str | None) -> Pipeline:
    return Pipeline([('features',FeatureUnion([
        ('words',TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True)),
        ('chars',TfidfVectorizer(analyzer='char',ngram_range=(3,5),sublinear_tf=True))])),
        ('classifier',LogisticRegression(C=c,class_weight=weight,random_state=20261207,max_iter=1500))])


def training_data(rows: list[dict], calls: dict, proposals: dict, task: str) -> dict:
    if task not in TASKS or any(r['partition']!='development' for r in rows):raise ValueError('DEVELOPMENT_TARGETS_ONLY')
    texts=[];targets=[];groups=[];call_ids=[];roles=[];excluded=0;call_support={}
    for row in rows:
        a=proposals[row['call_id']]['annotation'];call=calls[row['call_id']]
        if not proposals[row['call_id']]['structural_validation']['passed']:raise ValueError('UNVALIDATED_PROPOSAL')
        call_targets=[]
        for i,u in enumerate(call):
            if task!='profanity' and u['speaker']!=('Customer' if task=='verification_response' else 'Agent'):continue
            endpoint='agent_profanity' if u['speaker']=='Agent' else 'customer_profanity'
            target=endpoint if task=='profanity' else task
            if i in a['uncertain_events'][target]:excluded+=1;continue
            if task=='profanity':positive=a['evidence'][endpoint]
            elif task=='verification_completion':positive=[t['completion_id'] for t in a['events'][task]]
            else:positive=a['events'][task]
            value=int(i in positive)
            texts.append(input_text(call,i,task));targets.append(value);groups.append(row['group_id']);call_ids.append(row['call_id']);roles.append(u['speaker']);call_targets.append(value)
        call_support[row['call_id']]=call_targets
    support={'positive_utterances':sum(targets),'negative_utterances':len(targets)-sum(targets),
             'uncertain_utterances_excluded':excluded,'eligible_calls':sum(bool(t) for t in call_support.values()),
             'positive_calls':sum(any(t) for t in call_support.values()),
             'negative_calls':sum(bool(t) and not any(t) for t in call_support.values()),
             'positive_groups':len({g for g,y in zip(groups,targets) if y}),
             'negative_utterance_groups':len({g for g,y in zip(groups,targets) if not y}),
             'eligible_groups':len(set(groups))}
    return dict(texts=texts,targets=targets,groups=groups,call_ids=call_ids,roles=roles,support=support)


def select_model(data: dict) -> tuple[Pipeline | None,dict]:
    x=data['texts'];y=np.asarray(data['targets']);groups=np.asarray(data['groups'])
    if len(set(y))<2:return None,{'status':'unavailable_one_class','support':data['support']}
    folds=list(GroupKFold(n_splits=min(3,len(set(groups)))).split(x,y,groups))
    experiments=[]
    for c in (.1,1.,10.):
        for weight in (None,'balanced'):
            predicted=np.full(len(y),-1);fold_report=[]
            for fold,(train,valid) in enumerate(folds):
                assert not set(groups[train])&set(groups[valid])
                if len(set(y[train]))<2:
                    fold_report.append({'fold':fold,'status':'unavailable_training_class','validation_utterances':len(valid)})
                    continue
                model=pipeline(c,weight);model.fit([x[i] for i in train],y[train])
                predicted[valid]=model.predict([x[i] for i in valid])
                fold_report.append({'fold':fold,'status':'scored','train_groups':len(set(groups[train])),
                    'validation_groups':len(set(groups[valid])),'validation_positive':int(sum(y[valid])),
                    'validation_negative':int(sum(y[valid]==0))})
            scored=predicted>=0
            score=float(f1_score(y[scored],predicted[scored],average='macro',labels=[0,1],zero_division=0)) if any(scored) else None
            experiments.append({'C':c,'class_weight':weight,'macro_f1':score,'scored_utterances':int(sum(scored)),
                'confusion_tn_fp_fn_tp':confusion_matrix(y[scored],predicted[scored],labels=[0,1]).ravel().tolist() if any(scored) else None,
                'folds':fold_report})
    viable=[e for e in experiments if e['macro_f1'] is not None]
    chosen=max(viable,key=lambda e:(e['macro_f1'],-e['C'],e['class_weight'] is None)) if viable else {'C':1.,'class_weight':'balanced','macro_f1':None}
    model=pipeline(chosen['C'],chosen['class_weight']);model.fit(x,y)
    return model,{'status':'trained','support':data['support'],'selected':chosen,'candidates':experiments,
        'validation_semantics':'3-fold grouped development weak-label agreement; not independent gold or nested CV',
        'threshold':.5}


def predict(call: list[dict], artifact: dict) -> dict:
    if validate_call(call):raise ValueError('INVALID_CALL')
    result=empty_result();events=result['events'];spans=result['event_spans'];unavailable=[]
    for task in TASKS:
        model=artifact['models'][task]
        if model is None:unavailable.append(task);continue
        ids=list(range(len(call))) if task=='profanity' else [i for i,u in enumerate(call) if u['speaker']==('Customer' if task=='verification_response' else 'Agent')]
        probabilities=model.predict_proba([input_text(call,i,task) for i in ids])[:,1] if ids else []
        for i,p in zip(ids,probabilities):
            if p<artifact['threshold']:continue
            if task=='profanity':result['evidence']['agent_profanity' if call[i]['speaker']=='Agent' else 'customer_profanity'].append(i)
            elif task!='verification_completion':
                if task=='verification_response' and (i==0 or i-1 not in events['verification_request'] or
                        response_label(call[i-1]['text'],call[i]['text'])!='present'):
                    result['uncertain_events'][task].append(i)
                    continue
                events[task].append(i)
                anchors=financial_spans(call[i]['text'],i) if task=='financial_disclosure' else []
                spans[task].extend(anchors or [span(i,0,len(call[i]['text']))])
            else:
                # A learned acceptance positive needs traceable text and predicted
                # supporting events; lexical grounding never creates a model positive.
                if i>=2 and i-2 in events['verification_request'] and i-1 in events['verification_response']:
                    matches=[(m,k) for pattern,k in ((EXPLICIT,'explicit'),(CONTEXTUAL,'contextual')) if (m:=pattern.search(call[i]['text']))]
                    if matches and not CONTRADICTION.search(call[i]['text']):
                        m,k=min(matches,key=lambda pair:pair[0].start())
                        events['verification_completion'].append(dict(request_id=i-2,response_id=i-1,completion_id=i,
                            acceptance_kind=k,acceptance_span=[m.start(),m.end()]))
                        spans['verification_completion'].append(span(i,m.start(),m.end()))
                    else:result['uncertain_events']['verification_completion'].append(i)
                else:result['uncertain_events']['verification_completion'].append(i)
    result=aggregate(call,result)
    # Explicitly unavailable engine targets, never a rule fallback or a fake negative.
    for task in unavailable:
        if task=='profanity':
            result['labels']['agent_profanity']=result['labels']['customer_profanity']='unavailable'
        else:result['labels']['privacy_violation']='unavailable'
    return result
