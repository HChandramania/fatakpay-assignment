"""Fit the fixed ML baseline using validated private development proposals only."""
import json
from pathlib import Path
import joblib
from scripts.annotate import load_sources_partition
from src.annotations import atomic_json
from src.partition import validate_partition, digest
from src.weak_supervision import validate_provisional
from src.ml import train


def main():
    root=Path('results/private')
    manifest=json.loads((root/'partition_v1.json').read_text())
    validate_partition(manifest)
    rows=[r for r in manifest['records'] if r['partition']=='development']
    calls=load_sources_partition(Path('loan-collection-conversational-data'),rows)
    bundle=json.loads((root/'development_weak_v2.json').read_text())
    if bundle['manifest_fingerprint'] != manifest['fingerprint']:
        raise ValueError('MANIFEST_MISMATCH')
    for row in rows:
        p=bundle['proposals'][row['call_id']]
        if validate_provisional(p,row,calls[row['call_id']],manifest):
            raise ValueError('PROPOSAL_INVALID')
    artifact=train(rows,calls,bundle['proposals'])
    artifact.update(manifest_fingerprint=manifest['fingerprint'], policy_v2_sha256=bundle['policy_v2_sha256'],
                    proposal_fingerprint=digest(bundle))
    Path('models').mkdir(exist_ok=True)
    joblib.dump(artifact,'models/weak_tfidf_v2.joblib')
    summary={k:v for k,v in artifact.items() if k not in ('models','training_call_ids')}
    summary['available_targets']=[k for k,m in artifact['models'].items() if m is not None]
    atomic_json(root/'training_summary.json',summary)
    print(json.dumps(summary))


if __name__=='__main__':
    main()
