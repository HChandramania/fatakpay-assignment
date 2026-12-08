"""Generate private development proposals; never load held-out conversations/labels."""
import hashlib
import json
from pathlib import Path
from collections import Counter

from scripts.annotate import load_sources_partition
from src.annotations import atomic_json
from src.partition import validate_partition
from src.weak_supervision import generate


def main() -> None:
    root = Path('results/private')
    manifest = json.loads((root / 'partition_v1.json').read_text())
    validate_partition(manifest)
    rows = [r for r in manifest['records'] if r['partition'] == 'development']
    calls = load_sources_partition(Path('loan-collection-conversational-data'), rows)
    policy = hashlib.sha256(Path('docs/ANNOTATION_GUIDELINES_V2.md').read_bytes()).hexdigest()
    result = generate(rows, calls, manifest, policy)
    target = root / 'development_weak_v2.json'
    if target.exists():
        raise ValueError('PROPOSALS_EXIST_PRESERVE_HISTORY')
    atomic_json(target, result)
    summary = {'calls': len(rows), 'groups': len({r['group_id'] for r in rows}),
        'templates': result['template_count'], 'queued': len(result['review_queue']),
        'valid': sum(p['structural_validation']['passed'] for p in result['proposals'].values()),
        'human_reviewed': 0, 'origins': dict(Counter(p['origin'] for p in result['proposals'].values())),
        'support': {e: dict(Counter(p['annotation']['labels'][e] for p in result['proposals'].values()))
                    for e in ('agent_profanity', 'customer_profanity', 'privacy_violation')}}
    atomic_json(root / 'development_weak_summary.json', summary)
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
