"""Development-only exact-template weak supervision, with per-call validation."""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
import re
import unicodedata

from src.annotations import blank_record, validate_annotation, now
from src.detection import rules
from src.partition import digest


def template(call: list[dict]) -> list[list[str]]:
    result = []
    for u in call:
        text = unicodedata.normalize('NFKC', u['text']).casefold()
        # Restricted slots: never replace arbitrary words, verification cues or status.
        text = re.sub(r'(speaking (?:with|to) |this is |my name is )([a-z]+(?: [a-z]+)?)(?=[?.!,]|$)', r'\1<name>', text)
        text = re.sub(r'(calling from |from )([a-z]+(?: [a-z]+)? (?:bank|finance))\b', r'\1<lender>', text)
        text = re.sub(r'\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\b', '<month>', text)
        text = re.sub(r'\d+(?:[,.:/-]\d+)*', '<value>', text)
        result.append([u['speaker'], ' '.join(text.split())])
    return result


def validate_provisional(proposal: dict, row: dict, call: list[dict], manifest: dict) -> list[str]:
    # Reuse the legacy evidence/chronology validator without pretending weak origin is human.
    view = blank_record(row, manifest)
    view.update(deepcopy(proposal['annotation']))
    view.update(origin='human_manual', reviewer='structural_validator', updated_at=proposal['generated_at'])
    errors = validate_annotation(view, row, call, manifest)
    if proposal['source_sha256'] != row['sha256'] or proposal['partition'] != 'development':
        errors.append('PROVISIONAL_IDENTITY_INVALID')
    if proposal['human_reviewed'] is not False:
        errors.append('FALSE_REVIEW_ATTESTATION')
    return sorted(set(errors))


def generate(rows: list[dict], calls: dict, manifest: dict, policy_sha256: str) -> dict:
    if any(r['partition'] != 'development' for r in rows):
        raise ValueError('DEVELOPMENT_ONLY')
    buckets = defaultdict(list)
    for row in rows:
        buckets[(row['group_id'], digest(template(calls[row['call_id']])))] .append(row)
    proposals, queue = {}, []
    for (group, template_hash), members in sorted(buckets.items()):
        members.sort(key=lambda r: r['call_id'])
        representative = members[0]['call_id']
        base = rules(calls[representative])
        for row in members:
            cid = row['call_id']
            own = rules(calls[cid])
            equivalent = own == base
            annotation = deepcopy(base if equivalent else own)
            annotation['notes'] = 'Unresolved verification/disclosure context.' if annotation['events']['ambiguous'] else ''
            proposal = {'call_id': cid, 'partition': 'development', 'source_sha256': row['sha256'],
                'group_id': group, 'manifest_fingerprint': manifest['fingerprint'],
                'original_policy_sha256': manifest['policy_sha256'], 'policy_v2_sha256': policy_sha256,
                'template_sha256': template_hash, 'representative': representative,
                'origin': 'weakly_supervised' if cid == representative or not equivalent else 'template_propagated',
                'generator': 'local-deterministic-rules-v2', 'generated_at': now(),
                'human_reviewed': False, 'review_status': 'unreviewed', 'annotation': annotation}
            errors = validate_provisional(proposal, row, calls[cid], manifest)
            proposal['structural_validation'] = {'passed': not errors, 'errors': errors}
            proposals[cid] = proposal
            reasons = []
            if cid == representative:
                reasons.append('representative')
            if not equivalent:
                reasons.append('conflicting_per_call_detection')
            if 'ambiguous' in annotation['labels'].values():
                reasons.append('ambiguous')
            if errors:
                reasons.append('structural_failure')
            if reasons:
                queue.append({'call_id': cid, 'reasons': reasons})
    return {'schema_version': 2, 'partition': 'development', 'manifest_fingerprint': manifest['fingerprint'],
            'policy_v2_sha256': policy_sha256, 'proposals': proposals, 'review_queue': queue,
            'template_count': len(buckets)}
