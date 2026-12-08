"""Versioned local event detection with grounded within-utterance ordering."""
from __future__ import annotations

import re
from src.audit import validate_call
from src.detection import ENDPOINTS, PROFANITY

ATTRIBUTE = r'(?:date of birth|birth date|dob|(?:registered )?(?:address(?: city)?|city)|customer id|account number|aadhaar|ssn|last (?:four|4) digits)'
REQUEST = re.compile(r'\b(?:(?:please |can you |could you |would you )?(?:confirm|provide|tell me|share|state)|(?:please |can you |could you )verify|what (?:is|are))\b[^.!?;]{0,90}?\b'+ATTRIBUTE+r'\b',re.I)
INTENT = re.compile(r'\b(?:i|we)\s+(?:will|must|need to|have to|would like to)\s+(?:confirm|verify|state|share)\b',re.I)
EXPLICIT = re.compile(r'\b(?:identity (?:is )?verified|verified|verification (?:is )?(?:complete|successful)|(?:details|information|identity)[^.!?;]{0,18}(?:match|confirmed)|that matches)\b',re.I)
CONTEXTUAL = re.compile(r'\b(?:thank you|thanks)\b',re.I)
CONTRADICTION = re.compile(r"\b(?:not verified|not correct|incorrect|wrong|mismatch|does not match|didn't match|unable to verify)\b",re.I)
REFUSAL = re.compile(r"\b(?:refuse|won't|cannot|can't|not sharing|don't know|do not know|rather not)\b",re.I)
MONTH = r'(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)'
THREAT = re.compile(r"\b(?:i|we)(?:'ll| will| can| am going to| are going to)\s+(?:hurt|harm|beat|kill|smash)\s+(?:you|your family)\b",re.I)
REPORTED = re.compile(r'\b(?:called me|said to me|used the word|not (?:an? )?(?:idiot|stupid)|do not (?:say|use))\b',re.I)
# Finite development/synthetic financial categories, not a held-out-derived lexicon.
FINANCIAL = re.compile(
    r'\b(?:outstanding (?:balance|amount|dues?)|overdue (?:emi|amount|payment)|'
    r'(?:emi|balance|loan amount)\s*(?:of|is|:|rs\.?|inr|₹|\d)|'
    r'(?:payment|emi)[^.!?;]{0,35}(?:failed|overdue|pending|missed|bounced|unsuccessful|declined)|'
    r'(?:failed|missed|bounced) payment|(?:pending|unpaid) (?:dues?|amount|emi)|'
    r'(?:dues?|amount|balance)[^.!?;]{0,25}(?:due|pending|outstanding)|'
    r'loan (?:amount )?of\s+(?:rs\.?\s*|inr\s*|₹\s*)?\d[\d,]*|'
    r'account (?:number|ending)[^.!?;]{0,15}\d[\d -]*|loan is (?:overdue|defaulted))\b',re.I)


def span(i: int, start: int, end: int) -> dict:
    return {'utterance_id':i,'start':start,'end':end}


def request_attribute(text: str) -> str | None:
    match=REQUEST.search(text)
    if not match or INTENT.search(text[:match.end()]):
        return None
    t=match.group().casefold()
    if 'birth' in t or 'dob' in t:return 'dob'
    if 'city' in t:return 'city'
    if 'address' in t:return 'address'
    return 'identifier'


def response_label(request: str, response: str) -> str:
    attr=request_attribute(request)
    t=response.strip();lower=t.casefold()
    if not attr or REFUSAL.search(t):return 'absent'
    if re.fullmatch(r'(?:yes|no|yeah|yep|okay|ok|speaking)[.!]?',lower):return 'absent'
    if re.search(r'\b(?:eating|lunch|busy|call later|stop calling|why are you|pay tomorrow)\b',lower):return 'absent'
    if attr=='dob':
        relevant=bool(re.search(r'\d{1,4}[/-]\d{1,2}[/-]\d{1,4}',t) or re.search(r'\d.*\b'+MONTH+r'\b|\b'+MONTH+r'\b.*\d',t,re.I))
    elif attr=='identifier':
        relevant=bool(re.search(r'\d',t) or re.fullmatch(r'[A-Za-z]{2,8}-[A-Za-z0-9]{2,12}',t))
    elif attr=='city':
        relevant=bool(re.fullmatch(r"[A-Za-z][A-Za-z .'-]{1,55}[.!]?",t))
    else:
        relevant=len(t.split())>=2 and bool(re.search(r'\d|\b(?:road|street|lane|nagar|avenue)\b',t,re.I))
    if relevant and not re.search(r'\b(?:maybe|unsure|think|guess)\b',lower):return 'present'
    return 'ambiguous'


def financial_spans(text: str, i: int) -> list[dict]:
    result=[]
    for match in FINANCIAL.finditer(text):
        # Identifier requests without supplied values do not match these patterns.
        # Supplied customer-specific values remain disclosure even in a question.
        result.append(span(i,match.start(),match.end()))
    return result


def empty_result() -> dict:
    return {'labels':dict.fromkeys(ENDPOINTS,'absent'),
            'evidence':{e:[] for e in ENDPOINTS},
            'events':{k:[] for k in ('verification_request','verification_response','verification_completion','financial_disclosure','ambiguous')},
            'event_spans':{k:[] for k in ('verification_request','verification_response','verification_completion','financial_disclosure')},
            'uncertain_events':{k:[] for k in ('agent_profanity','customer_profanity','verification_request','verification_response','verification_completion','financial_disclosure')},
            'ambiguity_reasons':[]}


def aggregate(call: list[dict], result: dict) -> dict:
    """Aggregate selected events; textual spans resolve same-turn precedence only."""
    events=result['events'];spans=result['event_spans'];uncertain=result['uncertain_events']
    early=set();ambiguous=set();reasons=set()
    for d in events['financial_disclosure']:
        if d in uncertain['financial_disclosure']:
            ambiguous.add(d);reasons.add('uncertain_financial_disclosure');continue
        ds=[s for s in spans['financial_disclosure'] if s['utterance_id']==d]
        statuses=[]
        for disclosure in ds:
            completed=False;unclear=False
            for triple in events['verification_completion']:
                c=triple['completion_id']
                if c<d and call[c]['etime']<=call[d]['stime']:completed=True
                elif c==d:
                    acceptance=triple['acceptance_span']
                    if acceptance[1]<=disclosure['start']:completed=True
                    elif disclosure['end']>acceptance[0]:unclear=True
            if completed:statuses.append('verified');continue
            # A later/same-turn acceptance never creates retroactive compliance.
            possible_response=any(r<d and not (r+1<=d and call[r+1]['speaker']=='Agent' and
                CONTRADICTION.search(call[r+1]['text'])) for r in events['verification_response'])
            same_turn_after=any(t['completion_id']==d and disclosure['end']<=t['acceptance_span'][0] for t in events['verification_completion'])
            if same_turn_after:statuses.append('early')
            elif unclear or possible_response or any(r<d for r in uncertain['verification_response']):
                statuses.append('ambiguous');reasons.add('missing_or_uncertain_acceptance')
            else:statuses.append('early')
        if 'early' in statuses:early.add(d)
        if 'ambiguous' in statuses:ambiguous.add(d)
    events['ambiguous']=sorted(ambiguous)
    result['ambiguity_reasons']=sorted(reasons)
    result['evidence']['privacy_violation']=sorted(early)
    result['labels']['privacy_violation']='present' if early else ('ambiguous' if ambiguous else 'absent')
    for endpoint in ENDPOINTS[:2]:
        result['labels'][endpoint]='present' if result['evidence'][endpoint] else ('ambiguous' if uncertain[endpoint] else 'absent')
    return result


def rules(call: list[dict]) -> dict:
    if validate_call(call):raise ValueError('INVALID_CALL')
    result=empty_result();events=result['events'];spans=result['event_spans']
    for i,u in enumerate(call):
        text=u['text'];endpoint='agent_profanity' if u['speaker']=='Agent' else 'customer_profanity'
        if PROFANITY.search(text) or THREAT.search(text):
            if REPORTED.search(text):result['uncertain_events'][endpoint].append(i)
            else:result['evidence'][endpoint].append(i)
        if u['speaker']!='Agent':continue
        request=REQUEST.search(text)
        if request_attribute(text) and request:
            events['verification_request'].append(i)
            spans['verification_request'].append(span(i,request.start(),request.end()))
        fs=financial_spans(text,i)
        if fs:
            events['financial_disclosure'].append(i);spans['financial_disclosure'].extend(fs)
    for q in events['verification_request']:
        r=q+1;c=q+2
        if r>=len(call) or call[r]['speaker']!='Customer':continue
        status=response_label(call[q]['text'],call[r]['text'])
        if status=='ambiguous':result['uncertain_events']['verification_response'].append(r)
        if status!='present':continue
        events['verification_response'].append(r)
        spans['verification_response'].append(span(r,0,len(call[r]['text'])))
        if c>=len(call) or call[c]['speaker']!='Agent':continue
        text=call[c]['text']
        candidates=[(m,k) for pattern,k in ((EXPLICIT,'explicit'),(CONTEXTUAL,'contextual')) if (m:=pattern.search(text))]
        match,kind=min(candidates,key=lambda pair:pair[0].start()) if candidates else (None,None)
        if match and not CONTRADICTION.search(text):
            events['verification_completion'].append(dict(request_id=q,response_id=r,completion_id=c,
                acceptance_kind=kind,acceptance_span=[match.start(),match.end()]))
            spans['verification_completion'].append(span(c,match.start(),match.end()))
    return aggregate(call,result)
