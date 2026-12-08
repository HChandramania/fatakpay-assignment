"""Select grouped development baselines and save a separate v3 model artifact."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import joblib
from src.annotations import atomic_json
from src.annotations_v3 import validate_proposal
from src.partition import validate_partition,digest
from src.ml_v3 import TASKS,training_data,select_model
from scripts.annotate import load_sources_partition


def main() -> None:
    target=Path('models/weak_tfidf_v3.joblib');summary_path=Path('results/private/training_summary_v3.json')
    if target.exists() or summary_path.exists():raise ValueError('V3_MODEL_EXISTS_NO_OVERWRITE')
    root=Path('results/private');manifest=json.loads((root/'partition_v1.json').read_text());validate_partition(manifest)
    bundle=json.loads((root/'development_weak_v3.json').read_text())
    policy=hashlib.sha256(Path('docs/ANNOTATION_GUIDELINES_V3.md').read_bytes()).hexdigest()
    rows=[r for r in manifest['records'] if r['partition']=='development']
    calls=load_sources_partition(Path('loan-collection-conversational-data'),rows)
    if set(bundle['proposals'])!={r['call_id'] for r in rows} or bundle['manifest_fingerprint']!=manifest['fingerprint']:
        raise ValueError('DEVELOPMENT_COVERAGE_OR_BINDING_INVALID')
    models={};summaries={}
    for row in rows:
        if validate_proposal(bundle['proposals'][row['call_id']],row,manifest,calls[row['call_id']],policy):raise ValueError('ANNOTATION_INVALID')
    for task in TASKS:
        data=training_data(rows,calls,bundle['proposals'],task)
        models[task],summaries[task]=select_model(data)
        print(json.dumps({'task':task,'support':data['support'],'chosen':summaries[task].get('selected')}),flush=True)
    artifact={'models':models,'threshold':.5,'manifest_fingerprint':manifest['fingerprint'],
              'policy_v3_sha256':policy,'proposal_sha256':digest(bundle),
              'training_call_ids':[r['call_id'] for r in rows],
              'methodology':'event-specific weak targets; pooled speaker profanity; grouped development C/weight selection'}
    joblib.dump(artifact,target)
    atomic_json(summary_path,{'targets':summaries,'methodology':artifact['methodology'],
        'synthetic_training_examples':0,'threshold':.5,'development_cv':'weak-label agreement only; selection and reporting share folds'})


if __name__=='__main__':main()
