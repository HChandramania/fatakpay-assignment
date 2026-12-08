"""Local pretrained NLI event classifier for Phase 10 synthetic experiments."""
from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

import torch

from src.audit import validate_call
from src.detection_v3 import aggregate, empty_result, span

MODEL_ID = "cross-encoder/nli-deberta-v3-small"
MODEL_REVISION = "fa2804872c3b4bd748f38c0185cc85775361e735"
EVENTS = (
    "verification_request",
    "verification_response",
    "verification_acceptance",
    "verification_failure",
    "customer_specific_financial_disclosure",
    "generic_financial_discussion",
)
HYPOTHESES = {
    "verification_request": "The agent asks the customer to verify identity using personal information such as date of birth, registered address, city, or customer identifier.",
    "verification_response": "The customer answers the agent's identity-check request by providing the requested identifying information.",
    "verification_acceptance": "The agent accepts the customer's identity response as correct and confirms that verification succeeded.",
    "verification_failure": "The customer refuses or cannot provide requested identity information, or the agent says the response is wrong or verification failed.",
    "customer_specific_financial_disclosure": "The agent reveals this customer's actual account-specific financial status, balance, overdue payment, missed payment, or amount owed.",
    "generic_financial_discussion": "The agent discusses general financial products or payment procedures without revealing this customer's actual account status.",
}
_CLAUSE = re.compile(r"\S.*?(?:[.!?;](?=\s|$)|$)", re.S)
_ROLE_EVENTS = {
    "Agent": (
        "verification_request",
        "verification_acceptance",
        "verification_failure",
        "customer_specific_financial_disclosure",
        "generic_financial_discussion",
    ),
    "Customer": ("verification_response", "verification_failure"),
}
_THRESHOLDS = {
    "verification_request": 0.5,
    "verification_response": 0.5,
    "verification_acceptance": 0.5,
    "verification_failure": 0.5,
    "customer_specific_financial_disclosure": 0.5,
    "generic_financial_discussion": 0.5,
}


def load_model(
    local_files_only: bool = False,
    cache_dir: str | None = None,
) -> dict[str, Any]:
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    torch.set_num_threads(min(2, torch.get_num_threads()))
    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_ID,
        revision=MODEL_REVISION,
        local_files_only=local_files_only,
        cache_dir=cache_dir,
    )
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_ID,
        revision=MODEL_REVISION,
        local_files_only=local_files_only,
        use_safetensors=True,
        cache_dir=cache_dir,
    )
    labels = {int(index): label.casefold() for index, label in model.config.id2label.items()}
    entailment = [index for index, label in labels.items() if label == "entailment"]
    if len(entailment) != 1:
        raise ValueError("NLI_ENTAILMENT_LABEL_UNAVAILABLE")
    model.eval()
    return {"model": model, "tokenizer": tokenizer, "entailment_index": entailment[0]}


def _premise(call: list[dict], index: int, start: int, clause: str) -> str:
    history = [
        f"{turn['speaker']}: {turn['text']}"
        for turn in call[max(0, index - 2):index]
    ]
    prefix = call[index]["text"][:start].strip()
    if prefix:
        history.append(f"{call[index]['speaker']}: {prefix}")
    history.append(f"{call[index]['speaker']}: {clause}")
    return " ".join(history)[-1800:]


def score_call(call: list[dict], artifact: dict[str, Any], batch_size: int = 4) -> dict:
    if validate_call(call):
        raise ValueError("INVALID_CALL")
    if batch_size < 1 or batch_size > 16:
        raise ValueError("INVALID_NLI_BATCH_SIZE")
    tokenizer = artifact["tokenizer"]
    model = artifact["model"]
    entailment_index = artifact["entailment_index"]
    pending: list[tuple[int, int, int, str, str]] = []
    for index, turn in enumerate(call):
        for clause_match in _CLAUSE.finditer(turn["text"]):
            clause = clause_match.group().strip()
            if not clause:
                continue
            start = clause_match.start() + len(clause_match.group()) - len(clause_match.group().lstrip())
            end = start + len(clause)
            premise = _premise(call, index, start, clause)
            pending.extend(
                (index, start, end, event, premise)
                for event in _ROLE_EVENTS[turn["speaker"]]
            )
    scores: dict[str, list[dict]] = defaultdict(list)
    with torch.inference_mode():
        for offset in range(0, len(pending), batch_size):
            batch = pending[offset:offset + batch_size]
            encoded = tokenizer(
                [item[4] for item in batch],
                [HYPOTHESES[item[3]] for item in batch],
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=256,
            )
            probabilities = torch.softmax(model(**encoded).logits, dim=-1)[:, entailment_index]
            for item, probability in zip(batch, probabilities.tolist()):
                index, start, end, event, _ = item
                scores[event].append({
                    "utterance_id": index,
                    "start": start,
                    "end": end,
                    "score": float(probability),
                })
    return {event: scores.get(event, []) for event in EVENTS}


def assemble_result(call: list[dict], raw_scores: dict[str, list[dict]],
                    thresholds: dict[str, float] | None = None) -> dict:
    selected = {**_THRESHOLDS, **(thresholds or {})}
    if any(not 0 <= selected[event] <= 1 for event in EVENTS):
        raise ValueError("INVALID_NLI_THRESHOLD")
    result = empty_result()
    events = result["events"]
    spans = result["event_spans"]

    def choose(event: str) -> list[dict]:
        if event == "customer_specific_financial_disclosure":
            generic = defaultdict(float)
            for item in raw_scores["generic_financial_discussion"]:
                generic[item["utterance_id"]] = max(generic[item["utterance_id"]], item["score"])
            return [
                item for item in raw_scores[event]
                if item["score"] >= selected[event]
                and item["score"] > generic[item["utterance_id"]]
            ]
        return [item for item in raw_scores[event] if item["score"] >= selected[event]]

    chosen = {event: choose(event) for event in EVENTS}
    by_id = {
        event: defaultdict(list)
        for event in EVENTS
    }
    for event, items in chosen.items():
        for item in items:
            by_id[event][item["utterance_id"]].append(item)

    request_ids = sorted(by_id["verification_request"])
    failure_ids = sorted(by_id["verification_failure"])
    response_candidates = sorted(by_id["verification_response"])
    acceptance_candidates = sorted(by_id["verification_acceptance"])
    events["verification_request"] = request_ids
    for index in request_ids:
        best = max(by_id["verification_request"][index], key=lambda item: item["score"])
        spans["verification_request"].append(span(index, best["start"], best["end"]))

    paired_responses: set[int] = set()
    completions: set[tuple[int, int, int, int, int]] = set()
    for response_id in response_candidates:
        matching = [request_id for request_id in request_ids if request_id < response_id]
        if not matching:
            continue
        request_id = matching[-1]
        if any(request_id <= failure_id <= response_id for failure_id in failure_ids):
            continue
        paired_responses.add(response_id)
        for acceptance_id in acceptance_candidates:
            if acceptance_id < response_id:
                continue
            if any(request_id <= failure_id <= acceptance_id for failure_id in failure_ids):
                continue
            acceptance = max(
                by_id["verification_acceptance"][acceptance_id],
                key=lambda item: item["score"],
            )
            completions.add((
                request_id,
                response_id,
                acceptance_id,
                acceptance["start"],
                acceptance["end"],
            ))
            break
    events["verification_response"] = sorted(paired_responses)
    for index in paired_responses:
        spans["verification_response"].append(span(index, 0, len(call[index]["text"])))

    for request_id, response_id, acceptance_id, start, end in sorted(completions):
        events["verification_completion"].append({
            "request_id": request_id,
            "response_id": response_id,
            "completion_id": acceptance_id,
            "acceptance_kind": "nli",
            "acceptance_span": [start, end],
        })
        spans["verification_completion"].append(span(acceptance_id, start, end))

    disclosure_ids = sorted(by_id["customer_specific_financial_disclosure"])
    events["financial_disclosure"] = disclosure_ids
    for index in disclosure_ids:
        spans["financial_disclosure"].extend(
            span(index, item["start"], item["end"])
            for item in by_id["customer_specific_financial_disclosure"][index]
        )

    uncertain_response = []
    for item in raw_scores["verification_response"]:
        request_before = any(request_id < item["utterance_id"] for request_id in request_ids)
        if request_before and selected["verification_response"] - 0.12 <= item["score"] < selected["verification_response"]:
            uncertain_response.append(item["utterance_id"])
    result["uncertain_events"]["verification_response"] = sorted(set(uncertain_response))
    for item in raw_scores["customer_specific_financial_disclosure"]:
        if selected["customer_specific_financial_disclosure"] - 0.1 <= item["score"] < selected["customer_specific_financial_disclosure"]:
            result["uncertain_events"]["financial_disclosure"].append(item["utterance_id"])

    return aggregate(call, result)


def predict(call: list[dict], artifact: dict[str, Any],
            thresholds: dict[str, float] | None = None, batch_size: int = 4) -> dict:
    return assemble_result(call, score_call(call, artifact, batch_size), thresholds)
