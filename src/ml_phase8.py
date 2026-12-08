"""Optional Phase 8 semantic embedding experiment.

This module only runs when sentence-transformers is installed and its model is
available locally. It never sends text to an embedding API.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.metrics import f1_score

from src.detection_v3 import empty_result, aggregate, span


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
TASKS = ("profanity", "verification_request", "verification_response", "verification_completion", "financial_disclosure")


@dataclass
class EmbeddingReport:
    status: str
    support: dict
    development_macro_f1: float | None = None
    selected_c: float | None = None
    embedding_latency_ms: float | None = None


def context_text(call: list[dict], index: int) -> str:
    start = max(0, index - 2)
    turns = [
        f"{turn['speaker']}: {turn['text']}"
        for turn in call[start:index + 1]
    ]
    return " ".join(turns)


def load_encoder():
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        return None, "dependency_unavailable"
    try:
        encoder = SentenceTransformer(MODEL_NAME, local_files_only=True)
        return encoder, "ready"
    except Exception:
        return None, "model_cache_unavailable"


def pooled_utterance_data(calls: dict, proposals: dict, rows: list[dict]) -> dict:
    texts: list[str] = []
    targets: list[int] = []
    groups: list[str] = []
    for row in rows:
        call = calls[row["call_id"]]
        annotation = proposals[row["call_id"]]["annotation"]
        for index, turn in enumerate(call):
            uncertain = (
                index in annotation["uncertain_events"]["agent_profanity"]
                or index in annotation["uncertain_events"]["customer_profanity"]
            )
            if uncertain:
                continue
            endpoint = "agent_profanity" if turn["speaker"] == "Agent" else "customer_profanity"
            texts.append(f"{turn['speaker']}: {turn['text']}")
            targets.append(int(index in annotation["evidence"][endpoint]))
            groups.append(row["group_id"])
    return {"texts": texts, "targets": np.asarray(targets), "groups": np.asarray(groups)}


def event_utterance_data(calls: dict, proposals: dict, rows: list[dict], task: str) -> dict:
    texts: list[str] = []
    targets: list[int] = []
    groups: list[str] = []
    uncertain_count = 0
    for row in rows:
        call = calls[row["call_id"]]
        annotation = proposals[row["call_id"]]["annotation"]
        for index, turn in enumerate(call):
            if task == "verification_response" and turn["speaker"] != "Customer":
                continue
            if task != "profanity" and task != "verification_response" and turn["speaker"] != "Agent":
                continue
            uncertain_count += int(index in annotation["uncertain_events"].get(task, []))
            if index in annotation["uncertain_events"].get(task, []):
                continue
            if task == "verification_completion":
                positives = [item["completion_id"] for item in annotation["events"]["verification_completion"]]
            else:
                positives = annotation["events"][task]
            texts.append(context_text(call, index))
            targets.append(int(index in positives))
            groups.append(row["group_id"])
    return {
        "texts": texts,
        "targets": np.asarray(targets),
        "groups": np.asarray(groups),
        "uncertain_count": uncertain_count,
    }


def select_embedding_model(embeddings: np.ndarray, targets: np.ndarray, groups: np.ndarray) -> tuple[LogisticRegression | None, dict]:
    if len(set(targets.tolist())) < 2:
        return None, {"status": "unavailable_one_class"}
    unique_groups = np.unique(groups)
    folds = list(GroupKFold(n_splits=min(3, len(unique_groups))).split(embeddings, targets, groups))
    candidates = []
    predicted = np.full(len(targets), -1)
    for weight in (None, "balanced"):
        for c in (0.1, 1.0, 10.0):
            predicted[:] = -1
            scored = np.zeros(len(targets), dtype=bool)
            for train, valid in folds:
                if len(set(targets[train].tolist())) < 2:
                    continue
                model = LogisticRegression(C=c, class_weight=weight, max_iter=1500, random_state=20261207)
                model.fit(embeddings[train], targets[train])
                predicted[valid] = model.predict(embeddings[valid])
                scored[valid] = True
            if not scored.any():
                score = None
            else:
                score = float(f1_score(targets[scored], predicted[scored], average="macro", labels=[0, 1], zero_division=0))
            candidates.append({"C": c, "class_weight": weight, "macro_f1": score})
    viable = [candidate for candidate in candidates if candidate["macro_f1"] is not None]
    if not viable:
        return None, {"status": "unavailable_insufficient_folds", "candidates": candidates}
    selected = max(viable, key=lambda candidate: (candidate["macro_f1"], candidate["C"] == 1.0, candidate["C"] == 0.1))
    model = LogisticRegression(
        C=selected["C"],
        class_weight=selected["class_weight"],
        max_iter=1500,
        random_state=20261207,
    )
    model.fit(embeddings, targets)
    return model, {"status": "trained", "selected": selected, "candidates": candidates}


def predict(call: list[dict], artifact: dict) -> dict:
    result = empty_result()
    if artifact["status"] != "ready":
        result["labels"] = {
            "agent_profanity": "unavailable",
            "customer_profanity": "unavailable",
            "privacy_violation": "unavailable",
        }
        return result

    encoder = artifact["_encoder"]
    models = artifact["models"]
    threshold = artifact["threshold"]
    events = result["events"]
    spans = result["event_spans"]

    profanity = models["profanity"]
    profanity_text = [f"{turn['speaker']}: {turn['text']}" for turn in call]
    probabilities = profanity.predict_proba(encoder.encode(profanity_text, convert_to_numpy=True, show_progress_bar=False))[:, 1]
    for index, probability in enumerate(probabilities):
        if probability >= threshold:
            endpoint = "agent_profanity" if call[index]["speaker"] == "Agent" else "customer_profanity"
            result["evidence"][endpoint].append(index)

    for task in ("verification_request", "verification_response", "verification_completion", "financial_disclosure"):
        model = models[task]
        if model is None:
            continue
        eligible = [
            (index, context_text(call, index))
            for index, turn in enumerate(call)
            if ((task == "verification_response" and turn["speaker"] == "Customer")
                or (task != "verification_response" and turn["speaker"] == "Agent"))
        ]
        if not eligible:
            continue
        ids, texts = zip(*eligible)
        probabilities = model.predict_proba(encoder.encode(list(texts), convert_to_numpy=True, show_progress_bar=False))[:, 1]
        for utterance_id, probability in zip(ids, probabilities):
            if probability < threshold:
                continue
            if task == "verification_completion":
                if utterance_id >= 2 and utterance_id - 2 in events["verification_request"] and utterance_id - 1 in events["verification_response"]:
                    from src.detection_v3 import EXPLICIT, CONTEXTUAL, CONTRADICTION
                    candidates = [
                        (match, kind)
                        for pattern, kind in ((EXPLICIT, "explicit"), (CONTEXTUAL, "contextual"))
                        if (match := pattern.search(call[utterance_id]["text"]))
                    ]
                    if candidates:
                        match, kind = min(candidates, key=lambda item: item[0].start())
                        if not CONTRADICTION.search(call[utterance_id]["text"]):
                            events["verification_completion"].append({
                                "request_id": utterance_id - 2,
                                "response_id": utterance_id - 1,
                                "completion_id": utterance_id,
                                "acceptance_kind": kind,
                                "acceptance_span": [match.start(), match.end()],
                            })
                            spans["verification_completion"].append(span(utterance_id, match.start(), match.end()))
            elif task == "financial_disclosure":
                events[task].append(utterance_id)
                from src.detection_v3 import financial_spans
                spans[task].extend(financial_spans(call[utterance_id]["text"], utterance_id))
            else:
                events[task].append(utterance_id)
                spans[task].append(span(utterance_id, 0, len(call[utterance_id]["text"])))

    result = aggregate(call, result)
    for endpoint in ("agent_profanity", "customer_profanity"):
        if not result["evidence"][endpoint]:
            result["labels"][endpoint] = "absent"
    return result
