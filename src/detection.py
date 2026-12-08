"""Local pattern engine and shared temporal aggregation. No network or persistence."""
from __future__ import annotations

import re
from src.audit import validate_call

ENDPOINTS = ('agent_profanity', 'customer_profanity', 'privacy_violation')
PROFANITY = re.compile(r'\b(fuck\w*|shit|bullshit|bastard\w*|asshole\w*|idiot\w*|stupid|moron\w*|worthless|bloody fool|shut up|harami|chutiya|madarchod|bhenchod)\b', re.I)
REQUEST = re.compile(r'\b(confirm|verify|provide|tell|share|what|state)\b.*\b(date of birth|dob|birth date|address|customer id|account number|aadhaar|ssn|last (?:four|4) digits)\b', re.I)
DISCLOSURE = re.compile(r'\b(outstanding (?:balance|amount)|overdue (?:emi|amount|payment)|(?:emi|balance|loan amount)\s*(?:of|is|:|rs\.?|inr|₹|\d)|(?:payment|emi).{0,25}(?:failed|overdue|pending|missed)|(?:failed|missed) payment|account (?:number|ending).{0,12}\d|loan is (?:overdue|defaulted))\b', re.I)
ACCEPT = re.compile(r'\b(verified|verification (?:is )?(?:complete|successful)|(?:details|information|identity).{0,12}(?:match|confirmed)|thank you|thanks)\b', re.I)
REFUSAL = re.compile(r"\b(no|refuse|won't|cannot|can't|why|not sharing|don't know)\b", re.I)
MENTION = re.compile(r'\b(said|called me|used the word|not (?:an? )?(?:idiot|stupid)|do not (?:say|use))\b', re.I)


def aggregate(call: list[dict], events: dict, profanity: dict[str, list[int]]) -> dict:
    """Completion must precede disclosure; same-turn/overlap remains ambiguous."""
    uncertain = set(events['ambiguous'])
    completions = [t['completion_id'] for t in events['verification_completion']]
    early = []
    for d in events['financial_disclosure']:
        if d in uncertain:
            continue
        if any(c == d or (call[c]['stime'] < call[d]['etime'] and call[d]['stime'] < call[c]['etime']) for c in completions):
            uncertain.add(d)
        elif not any(c < d and call[c]['etime'] <= call[d]['stime'] for c in completions):
            early.append(d)
    events['ambiguous'] = sorted(uncertain)
    labels = {e: 'present' if profanity[e] else 'absent' for e in ENDPOINTS[:2]}
    labels['privacy_violation'] = 'present' if early else ('ambiguous' if uncertain else 'absent')
    return {'labels': labels, 'evidence': dict(profanity, privacy_violation=early), 'events': events}


def rules(call: list[dict]) -> dict:
    if validate_call(call):
        raise ValueError('INVALID_CALL')
    events = {k: [] for k in ('verification_request', 'verification_response', 'verification_completion', 'financial_disclosure', 'ambiguous')}
    profanity = {e: [] for e in ENDPOINTS[:2]}
    pending = response = None
    for i, u in enumerate(call):
        text = u['text']
        if PROFANITY.search(text):
            if MENTION.search(text):
                # Context-dependent reported/negated language is excluded conservatively.
                pass
            else:
                profanity['agent_profanity' if u['speaker'] == 'Agent' else 'customer_profanity'].append(i)
        if u['speaker'] == 'Customer':
            if pending is not None and i == pending + 1 and not REFUSAL.search(text):
                # A bare yes/name confirmation cannot answer a substantive identity factor.
                if len(text.split()) >= 3 or re.search(r'\d', text):
                    response = i
                    events['verification_response'].append(i)
                else:
                    events['ambiguous'].append(i)
            continue
        if REQUEST.search(text):
            events['verification_request'].append(i)
            pending, response = i, None
        if response is not None and i == response + 1:
            if ACCEPT.search(text) and not re.search(r'\b(not|incorrect|wrong|mismatch)\b', text, re.I):
                events['verification_completion'].append({'request_id': pending, 'response_id': response, 'completion_id': i})
            else:
                events['ambiguous'].append(i)
            pending = response = None
        if DISCLOSURE.search(text) and not REQUEST.search(text):
            events['financial_disclosure'].append(i)
    if pending is not None and response is not None:
        events['ambiguous'].append(response)
    # Unresolved verification affects subsequent candidate disclosures only.
    uncertain = events['ambiguous'][:]
    events['ambiguous'] += [d for d in events['financial_disclosure'] if any(a <= d for a in uncertain)]
    return aggregate(call, events, profanity)
