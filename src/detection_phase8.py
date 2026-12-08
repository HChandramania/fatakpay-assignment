"""Phase 8 development-only improvements kept separate from frozen rubric v3."""
from __future__ import annotations

import re

from src.audit import validate_call
from src.detection_v3 import (
    CONTRADICTION,
    CONTEXTUAL,
    EXPLICIT,
    REFUSAL,
    REQUEST,
    aggregate,
    empty_result,
    response_label,
    span,
)


def masked_word_pattern(text: str) -> str:
    return re.sub(r"[^a-z]", "", text.casefold())


EXPLICIT_ABUSE = re.compile(
    r"\b(?:"
    r"fuck(?:ing|ed|er)?|shit(?:head|ty)?|bullshit|bastard(?:s)?|"
    r"ass(?:hole|hat)|d(?:a|@)mn(?:ed)?|dammit|son of a bitch|"
    r"idiot(?:ic)?|moron(?:ic)?|stupid|dumb(?:ass)?|worthless|"
    r"bloody fool|shut up|harami|chutiya|madarchod|bhenchod|"
    r"piece of (?:trash|shit)|scumbag|loser|pathetic"
    r")\b",
    re.I,
)

MASKED_ABUSE = re.compile(
    r"(?:f[\W_]*u[\W_]*c[\W_]*k|s[\W_]*h[\W_]*i[\W_]*t|"
    r"b[\W_]*i[\W_]*t[\W_]*c[\W_]*h|a[\W_]*s[\W_]*s[\W_]*h[\W_]*o[\W_]*l[\W_]*e)",
    re.I,
)

TARGETED_INSULT = re.compile(
    r"\b(?:you are|you're|ur)\s+(?:a\s+)?(?:"
    r"worthless|pathetic|useless|disgusting|pathetic loser|"
    r"piece of trash|scumbag|jerk|liar|idiot|moron|stupid|dumbass"
    r")\b",
    re.I,
)

ABUSIVE_THREAT = re.compile(
    r"\b(?:i|we)(?:'ll| will| am going to| are going to)\s+"
    r"(?:hurt|harm|beat|kill|destroy|smash)\s+(?:you|your family)\b",
    re.I,
)

REPORTED_ABUSE = re.compile(
    r"\b(?:called me|said to me|used the word|does not mean|do not (?:say|use)|"
    r"not (?:an? )?(?:idiot|stupid|moron)|quoted word)\b",
    re.I,
)

FINANCIAL_PHASE8 = re.compile(
    r"\b(?:"
    r"outstanding (?:balance|amount|dues?|principal)|"
    r"overdue (?:emi|amount|payment|balance)|"
    r"(?:emi|balance|loan amount|amount due|total dues?|arrears)"
    r"(?:\s+(?:is|of|due|owing|remains?|stands?\s+at)|\s*[:=]|\s*[₹$]|\s+\d)"
    r"|(?:you owe|you owe us|payment of|loan for|principal of)"
    r"(?:[^.!?;]{0,20})(?:rs\.?|inr|₹|[$]|\d)"
    r"|(?:payment|emi)[^.!?;]{0,40}(?:failed|bounced|missed|overdue|pending|unsuccessful|declined)"
    r"|(?:failed|missed|bounced|declined)[^.!?;]{0,20}(?:payment|emi)"
    r"|account (?:number|ending|balance)[^.!?;]{0,18}\d[\d -]*"
    r"|loan (?:is )?(?:overdue|defaulted|closed|active)"
    r"|(?:pending|unpaid)[^.!?;]{0,20}(?:dues?|amount|emi)"
    r")\b",
    re.I,
)


def financial_spans(text: str, utterance_id: int) -> list[dict]:
    return [
        span(utterance_id, match.start(), match.end())
        for match in FINANCIAL_PHASE8.finditer(text)
    ]


def rules(call: list[dict]) -> dict:
    if validate_call(call):
        raise ValueError("INVALID_CALL")

    result = empty_result()
    events = result["events"]
    event_spans = result["event_spans"]

    for i, utterance in enumerate(call):
        text = utterance["text"]
        endpoint = "agent_profanity" if utterance["speaker"] == "Agent" else "customer_profanity"

        matched = (
            EXPLICIT_ABUSE.search(text)
            or TARGETED_INSULT.search(text)
            or MASKED_ABUSE.search(text)
            or ABUSIVE_THREAT.search(text)
        )
        if matched and not REPORTED_ABUSE.search(text):
            result["evidence"][endpoint].append(i)
        elif matched:
            result["uncertain_events"][endpoint].append(i)

        if utterance["speaker"] != "Agent":
            continue

        request = REQUEST.search(text)
        if request and re.search(
            r"\b(?:dob|date of birth|birth date|address|city|customer id|account number|aadhaar|ssn|last four digits)\b",
            text,
            re.I,
        ):
            events["verification_request"].append(i)
            event_spans["verification_request"].append(
                span(i, request.start(), request.end())
            )

        disclosures = financial_spans(text, i)
        if disclosures:
            events["financial_disclosure"].append(i)
            event_spans["financial_disclosure"].extend(disclosures)

    for request_id in events["verification_request"]:
        response_id = request_id + 1
        if response_id >= len(call) or call[response_id]["speaker"] != "Customer":
            continue
        if REFUSAL.search(call[response_id]["text"]):
            continue
        status = response_label(call[request_id]["text"], call[response_id]["text"])
        if status == "absent":
            continue
        if status == "ambiguous":
            result["uncertain_events"]["verification_response"].append(response_id)
            continue
        events["verification_response"].append(response_id)
        event_spans["verification_response"].append(
            span(response_id, 0, len(call[response_id]["text"]))
        )

        completion_id = response_id + 1
        if completion_id >= len(call) or call[completion_id]["speaker"] != "Agent":
            continue
        text = call[completion_id]["text"]
        candidates = [
            (match, kind)
            for pattern, kind in ((EXPLICIT, "explicit"), (CONTEXTUAL, "contextual"))
            if (match := pattern.search(text))
        ]
        if not candidates:
            continue
        match, kind = min(candidates, key=lambda item: item[0].start())
        if CONTRADICTION.search(text):
            continue
        events["verification_completion"].append(
            {
                "request_id": request_id,
                "response_id": response_id,
                "completion_id": completion_id,
                "acceptance_kind": kind,
                "acceptance_span": [match.start(), match.end()],
            }
        )
        event_spans["verification_completion"].append(
            span(completion_id, match.start(), match.end())
        )

    return aggregate(call, result)
