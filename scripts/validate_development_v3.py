"""Grouped call-endpoint validation and full development checks, no test access."""
from __future__ import annotations
from collections import Counter
import json
from pathlib import Path
import joblib
import numpy as np
from sklearn.model_selection import GroupKFold
from src.annotations import atomic_json
from src.annotations_v3 import validate_result
from src.detection import ENDPOINTS
from src.ml_v3 import TASKS,training_data,pipeline,predict
from src.evaluation import metrics
from scripts.annotate import load_sources_partition


def main() -> None:
    root=Path('results/private');target=root/'development_validation_v3.json'
    if target.exists():raise ValueError('VALIDATION_EXISTS_NO_OVERWRITE')
    manifest=json.loads((root/'partition_v1.json').read_text());bundle=json.loads((root/'development_weak_v3.json').read_text())
    summary=json.loads((root/'training_summary_v3.json').read_text())
    rows=[r for r in manifest['records'] if r['partition']=='development']
    calls=load_sources_partition(Path('loan-collection-conversational-data'),rows)
    final=joblib.load('models/weak_tfidf_v3.joblib')
    errors=Counter()
    for row in rows:
        errors.update(validate_result(predict(calls[row['call_id']],final),calls[row['call_id']]))
    if errors:raise ValueError('DEVELOPMENT_PREDICTION_VALIDATION_FAILED:'+','.join(errors))
    outputs={};folds=[]
    groups=np.asarray([r['group_id'] for r in rows])
    for fold,(train,valid) in enumerate(GroupKFold(n_splits=3).split(rows,groups=groups)):
        train_rows=[rows[i] for i in train];valid_rows=[rows[i] for i in valid]
        assert not set(groups[train])&set(groups[valid])
        models={};unavailable=[]
        for task in TASKS:
            data=training_data(train_rows,calls,bundle['proposals'],task)
            if len(set(data['targets']))<2:models[task]=None;unavailable.append(task);continue
            selected=summary['targets'][task]['selected']
            models[task]=pipeline(selected['C'],selected['class_weight']);models[task].fit(data['texts'],data['targets'])
        for row in valid_rows:
            outputs[row['call_id']]=predict(calls[row['call_id']],dict(models=models,threshold=.5))
        folds.append({'fold':fold,'training_calls':len(train),'validation_calls':len(valid),
            'training_groups':len(set(groups[train])),'validation_groups':len(set(groups[valid])),'unavailable_targets':unavailable})
        print(json.dumps(folds[-1]),flush=True)
    report={'design':'3-fold group-disjoint development validation against weak v3 labels; non-nested selected hyperparameters',
            'limitations':'Hyperparameter selection used development folds; selection optimism and weak-label circularity remain.',
            'folds':folds,'full_development_prediction_schema_errors':dict(errors),
            'endpoints':{e:metrics([bundle['proposals'][r['call_id']]['annotation']['labels'][e] for r in rows],
                                   [outputs[r['call_id']]['labels'][e] for r in rows]) for e in ENDPOINTS}}
    atomic_json(target,report);atomic_json(root/'development_oof_predictions_v3.json',outputs)
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
