"""V3 structural validation, separate from immutable legacy annotation contracts."""
from __future__ import annotations
from copy import deepcopy
from src.audit import validate_call
from src.detection import ENDPOINTS
from src.detection_v3 import empty_result, aggregate, response_label, CONTRADICTION

TARGETS=('agent_profanity','customer_profanity','verification_request','verification_response','verification_completion','financial_disclosure')


def validate_result(result: dict, call: list[dict]) -> list[str]:
    errors=[]
    expected=empty_result()
    if validate_call(call):return ['INVALID_CALL']
    if not isinstance(result,dict) or set(result)!=set(expected):return ['RESULT_FIELDS_INVALID']
    labels=result['labels'];events=result['events'];evidence=result['evidence']
    if (not isinstance(labels,dict) or set(labels)!=set(ENDPOINTS) or
        any(v not in ('present','absent','ambiguous') for v in labels.values()) or
        not isinstance(evidence,dict) or set(evidence)!=set(ENDPOINTS) or
        not isinstance(events,dict) or set(events)!=set(expected['events']) or
        not isinstance(result['event_spans'],dict) or set(result['event_spans'])!=set(expected['event_spans']) or
        not isinstance(result['uncertain_events'],dict) or set(result['uncertain_events'])!=set(TARGETS) or
        not isinstance(result['ambiguity_reasons'],list) or not all(isinstance(s,str) for s in result['ambiguity_reasons'])):
        return ['RESULT_SCHEMA_INVALID']
    def ids(values,role=None):
        if not isinstance(values,list) or any(type(i) is not int or not 0<=i<len(call) for i in values):return False
        return len(values)==len(set(values)) and (role is None or all(call[i]['speaker']==role for i in values))
    for e,values in evidence.items():
        if not ids(values,'Customer' if e=='customer_profanity' else 'Agent'):errors.append('EVIDENCE_IDS_INVALID')
        if labels[e]=='present' and not values:errors.append('POSITIVE_EVIDENCE_REQUIRED')
        if labels[e]=='absent' and values:errors.append('NEGATIVE_EVIDENCE_CONFLICT')
    for event in ('verification_request','verification_response','financial_disclosure','ambiguous'):
        if not ids(events[event],None if event=='ambiguous' else ('Customer' if event=='verification_response' else 'Agent')):errors.append('EVENT_IDS_INVALID')
    if not isinstance(events['verification_completion'],list):errors.append('TRIPLE_SCHEMA_INVALID')
    if errors:return sorted(set(errors))
    for event,values in result['uncertain_events'].items():
        role='Customer' if event in ('customer_profanity','verification_response') else 'Agent'
        if not ids(values,role):
            errors.append('UNCERTAIN_IDS_INVALID');continue
        positives=evidence[event] if event in ENDPOINTS else ([t.get('completion_id') for t in events['verification_completion'] if isinstance(t,dict)] if event=='verification_completion' and isinstance(events['verification_completion'],list) else events[event])
        if isinstance(positives,list) and set(values)&set(i for i in positives if type(i) is int):
            # FD candidates may have grounded spans while their materiality is unresolved.
            if event!='financial_disclosure':errors.append('EVENT_POSITIVE_UNCERTAIN_CONFLICT')
    if errors:return sorted(set(errors))
    for event,spans in result['event_spans'].items():
        if not isinstance(spans,list):errors.append('SPAN_SCHEMA_INVALID');continue
        span_ids=[]
        for s in spans:
            if not isinstance(s,dict) or set(s)!={'utterance_id','start','end'} or not ids([s.get('utterance_id')]):
                errors.append('SPAN_SCHEMA_INVALID');continue
            i=s['utterance_id'];a=s['start'];b=s['end']
            if type(a) is not int or type(b) is not int or not 0<=a<b<=len(call[i]['text']):errors.append('SPAN_BOUNDS_INVALID')
            if call[i]['speaker']!=('Customer' if event=='verification_response' else 'Agent'):errors.append('SPAN_ROLE_INVALID')
            span_ids.append(i)
        if event!='verification_completion' and set(span_ids)!=set(events[event]):errors.append('SPAN_EVENT_ALIGNMENT_INVALID')
    if errors:return sorted(set(errors))
    triples=events['verification_completion']
    if not isinstance(triples,list):return errors+['TRIPLE_SCHEMA_INVALID']
    cids=[]
    for t in triples:
        if not isinstance(t,dict) or set(t)!={'request_id','response_id','completion_id','acceptance_kind','acceptance_span'}:
            errors.append('TRIPLE_SCHEMA_INVALID');continue
        q,r,c=[t[k] for k in ('request_id','response_id','completion_id')]
        if not ids([q,c],'Agent') or not ids([r],'Customer'):
            errors.append('TRIPLE_IDS_INVALID');continue
        s=t['acceptance_span']
        if not isinstance(s,list) or len(s)!=2 or any(type(v) is not int for v in s) or not 0<=s[0]<s[1]<=len(call[c]['text']):
            errors.append('ACCEPTANCE_SPAN_INVALID');continue
        if t['acceptance_kind'] not in ('explicit','contextual'):errors.append('ACCEPTANCE_KIND_INVALID')
        from src.detection_v3 import EXPLICIT,CONTEXTUAL
        if not (EXPLICIT if t['acceptance_kind']=='explicit' else CONTEXTUAL).fullmatch(call[c]['text'][s[0]:s[1]]):errors.append('ACCEPTANCE_TEXT_INVALID')
        if not(q<r<c and call[q]['etime']<=call[r]['stime'] and call[r]['etime']<=call[c]['stime']):errors.append('TRIPLE_CHRONOLOGY_INVALID')
        if q not in events['verification_request'] or r not in events['verification_response']:errors.append('TRIPLE_SUPPORT_MISSING')
        if response_label(call[q]['text'],call[r]['text'])!='present' or CONTRADICTION.search(call[c]['text']):errors.append('TRIPLE_RELEVANCE_INVALID')
        if {'utterance_id':c,'start':s[0],'end':s[1]} not in result['event_spans']['verification_completion']:errors.append('ACCEPTANCE_SPAN_ALIGNMENT_INVALID')
        cids.append(c)
    if len(cids)!=len(set(cids)):errors.append('TRIPLE_DUPLICATE')
    if set(cids)!={s['utterance_id'] for s in result['event_spans']['verification_completion'] if isinstance(s,dict) and 'utterance_id' in s}:errors.append('ACCEPTANCE_EVENT_ALIGNMENT_INVALID')
    if errors:return sorted(set(errors))
    computed=aggregate(call,deepcopy(result))
    if computed!=result:errors.append('LABEL_TEMPORAL_AGGREGATION_CONFLICT')
    return errors


def validate_proposal(record: dict, row: dict, manifest: dict, call: list[dict], policy_hash: str) -> list[str]:
    errors=validate_result(record.get('annotation'),call)
    for k,v in {'call_id':row['call_id'],'source_sha256':row['sha256'],'group_id':row['group_id'],
                'partition':'development','manifest_fingerprint':manifest['fingerprint'],'policy_v3_sha256':policy_hash}.items():
        if record.get(k)!=v:errors.append('PROPOSAL_BINDING_INVALID')
    if record.get('human_reviewed') is not False or record.get('review_status')!='unreviewed':errors.append('REVIEW_ATTESTATION_INVALID')
    if record.get('origin')!='weakly_supervised_corrected' or not record.get('history'):errors.append('PROVENANCE_INVALID')
    if row.get('partition')!='development':errors.append('DEVELOPMENT_ONLY')
    return sorted(set(errors))
