from __future__ import annotations

import asyncio
import json

import pytest

from lab06_eval.live import candidate_from_model
from lab06_eval.monitoring import replay
from lab06_eval.pipeline import (
    DATA, LABELS, check_group_split, majority, publish_dataset, read_jsonl, review_queue, score_runs,
)


def test_majority_requires_two_matching_votes() -> None:
    assert majority(["answer", "answer", None], LABELS) == "answer"
    assert majority(["answer", None, None], LABELS) is None
    assert majority(["answer", "clarify", "abstain"], LABELS) is None
    with pytest.raises(ValueError):
        majority(["answer"], LABELS)


def test_review_corrects_a_unanimous_but_wrong_reference() -> None:
    candidates = read_jsonl(DATA / "candidates.jsonl")
    sources = json.loads((DATA / "course.json").read_text())
    assert any(row["id"] == "M2" and row["reason"] == "no majority" for row in review_queue(candidates, {}))
    unpublished = publish_dataset(candidates, {}, sources)
    assert {row["split"] for row in unpublished} == {"development"}
    reviewed = json.loads((DATA / "reviewed_labels.json").read_text())
    dataset = {row["id"]: row for row in publish_dataset(candidates, reviewed, sources)}
    assert dataset["M2"]["label"] == "clarify"
    assert dataset["S2"]["reference"] == "No. The demo slide deck is optional."
    assert dataset["P1"]["label_origin"] == "majority_provisional"
    heldout = {key: row for key, row in dataset.items() if row["split"] == "heldout"}
    scored = score_runs(read_jsonl(DATA / "runs.jsonl"), heldout, sources)
    assert len(scored) == 2 * len(heldout)
    assert any(row["council"] == "pass" and row["human"] == "fail" for row in scored)
    assert any(row["council"] is None for row in scored)


def test_related_cases_cannot_cross_the_split() -> None:
    rows = read_jsonl(DATA / "candidates.jsonl")
    rows[1]["split"] = "heldout"
    with pytest.raises(ValueError, match="cross the split"):
        check_group_split(rows)


def test_invalid_candidate_citation_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown source"):
        candidate_from_model({"question":"When?", "candidate_reference":"Week 14.",
                              "candidate_label":"answer", "source_ids":["missing"]}, 1, {})


def test_online_worker_samples_and_blocks_unapproved_write() -> None:
    sources = json.loads((DATA / "course.json").read_text())
    events = read_jsonl(DATA / "traffic.jsonl")

    async def replay_recorded_votes(event: dict) -> list:
        await asyncio.sleep(0)
        return event["monitor_votes"]

    traces, reviews = asyncio.run(replay(events, sources, replay_recorded_votes, random_rate=0))
    assert len(traces) == len(events)
    assert {row["trace_id"] for row in reviews} == {"tr-06", "tr-07"}
    assert all(row["response_delivered"] and "response" not in row for row in traces)
    blocked = next(row for row in traces if row["trace_id"] == "tr-06")
    assert blocked["write_blocked"]
    assert next(row for row in reviews if row["trace_id"] == "tr-06")["council"] == "pass"
