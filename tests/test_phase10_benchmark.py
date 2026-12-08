from collections import Counter

from src.phase10_benchmark import challenges


def test_phase10_benchmark_has_separate_balanced_partitions_and_unique_calls():
    cases = challenges()
    development = [case for case in cases if case["partition"] == "development"]
    evaluation = [case for case in cases if case["partition"] == "evaluation"]

    assert len(development) == 40
    assert 60 <= len(evaluation) <= 100
    assert len({case["case_id"] for case in cases}) == len(cases)
    dev_text = {turn["text"] for case in development for turn in case["call"]}
    eval_text = {turn["text"] for case in evaluation for turn in case["call"]}
    assert not dev_text.intersection(eval_text)

    for endpoint in ("agent_profanity", "customer_profanity", "privacy_violation"):
        support = Counter(case["labels"][endpoint] for case in evaluation)
        assert support["present"] >= 20
        assert support["absent"] >= 20
    assert any(case["labels"]["privacy_violation"] == "ambiguous" for case in evaluation)


def test_phase10_benchmark_calls_preserve_ordered_speaker_and_timestamps():
    for case in challenges():
        turns = case["call"]
        assert all(turn["speaker"] in ("Agent", "Customer") for turn in turns)
        assert all(turns[i]["stime"] <= turns[i]["etime"] <= turns[i + 1]["stime"]
                   for i in range(len(turns) - 1))
