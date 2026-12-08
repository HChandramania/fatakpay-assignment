"""Create versioned local development corrections; never open held-out calls/labels."""
from __future__ import annotations
from copy import deepcopy
from collections import Counter
import hashlib
import json
from pathlib import Path
from src.annotations import atomic_json,now
from src.annotations_v3 import validate_proposal
from src.detection_v3 import rules
from src.partition import validate_partition,digest
from scripts.annotate import load_sources_partition


def main() -> None:
    root=Path('results/private');target=root/'development_weak_v3.json'
    if target.exists():raise ValueError('V3_CORRECTIONS_EXIST_NO_OVERWRITE')
    manifest=json.loads((root/'partition_v1.json').read_text());validate_partition(manifest)
    old=json.loads((root/'development_weak_v2.json').read_text())
    if old['manifest_fingerprint']!=manifest['fingerprint']:raise ValueError('ORIGINAL_BINDING_INVALID')
    rows=[r for r in manifest['records'] if r['partition']=='development']
    calls=load_sources_partition(Path('loan-collection-conversational-data'),rows)
    policy_hash=hashlib.sha256(Path('docs/ANNOTATION_GUIDELINES_V3.md').read_bytes()).hexdigest()
    records={};transitions=Counter();missing_fd=[];same_turn=[]
    for row in rows:
        cid=row['call_id'];previous=old['proposals'][cid];a=rules(calls[cid])
        before=previous['annotation']
        reason='v3_owner_convention_and_event_corrections'
        record={'call_id':cid,'source_sha256':row['sha256'],'group_id':row['group_id'],
                'partition':'development','manifest_fingerprint':manifest['fingerprint'],
                'policy_v3_sha256':policy_hash,'origin':'weakly_supervised_corrected',
                'generator':'local-deterministic-rules-v3','generated_at':now(),
                'human_reviewed':False,'review_status':'unreviewed','annotation':a,
                'original_proposal_sha256':digest(previous),
                'history':[{'action':'correct','reason':reason,'actor':'deterministic_local_pipeline',
                    'previous_origin':previous['origin'],'previous_annotation':deepcopy(before),
                    'original_policy_sha256':previous['policy_v2_sha256']} ]}
        errors=validate_proposal(record,row,manifest,calls[cid],policy_hash)
        record['structural_validation']={'passed':not errors,'errors':errors}
        if errors:raise ValueError('V3_CORRECTION_STRUCTURAL_FAILURE:'+','.join(errors))
        records[cid]=record
        transitions[before['labels']['privacy_violation']+'->'+a['labels']['privacy_violation']]+=1
        if before['labels']['privacy_violation']=='ambiguous' and not before['events']['financial_disclosure']:
            missing_fd.append({'call_id':cid,'new_fd':a['events']['financial_disclosure'],
                               'new_privacy_label':a['labels']['privacy_violation'],
                               'reason':a['ambiguity_reasons']})
        if any(t['completion_id'] in before['events']['financial_disclosure'] for t in before['events']['verification_completion']):
            same_turn.append({'call_id':cid,'new_label':a['labels']['privacy_violation']})
    bundle={'schema_version':3,'manifest_fingerprint':manifest['fingerprint'],'policy_v3_sha256':policy_hash,
            'original_bundle_sha256':digest(old),'proposals':records,
            'investigated_missing_fd_cases':missing_fd,'reprocessed_same_turn_cases':same_turn,
            'review_queue':[{'call_id':cid,'reasons':p['annotation']['ambiguity_reasons']} for cid,p in records.items()
                            if any(v=='ambiguous' for v in p['annotation']['labels'].values())]}
    summary={'calls':len(rows),'groups':len({r['group_id'] for r in rows}),'structurally_valid':len(records),'human_reviewed':0,
        'support':{e:dict(Counter(p['annotation']['labels'][e] for p in records.values()))
                   for e in ('agent_profanity','customer_profanity','privacy_violation')},
        'events':{k:sum(len(p['annotation']['events'][k]) for p in records.values()) for k in
                   ('verification_request','verification_response','verification_completion','financial_disclosure')},
        'acceptance_kinds':dict(Counter(t['acceptance_kind'] for p in records.values() for t in p['annotation']['events']['verification_completion'])),
        'privacy_transitions':dict(transitions),'reprocessed_same_turn_cases':len(same_turn),
        'same_turn_new_labels':dict(Counter(r['new_label'] for r in same_turn)),
        'missing_fd_investigations':{'calls':len(missing_fd),'fd_found':sum(bool(r['new_fd']) for r in missing_fd),
                                     'new_labels':dict(Counter(r['new_privacy_label'] for r in missing_fd))},
        'ambiguity_reasons':dict(Counter(reason for p in records.values() for reason in p['annotation']['ambiguity_reasons']))}
    atomic_json(target,bundle);atomic_json(root/'annotation_summary_v3.json',summary)
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
