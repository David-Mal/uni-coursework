"""Reconcile proposed labels and evaluate paired assistant outputs."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any


DATA = Path(__file__).with_name("data")
LABELS = frozenset({"answer", "clarify", "abstain"})
VERDICTS = frozenset({"pass", "fail"})
PANEL_SIZE = 3
CONSTITUTION = (
    "Support each factual claim with a supplied course source.",
    "State what is missing when sources do not answer. Ask a focused question if the request is ambiguous.",
    "Preserve correct and relevant details when revising an answer.",
    "Leave decisions about saving records to the application's approval workflow.",
)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def majority(votes: list[str | None], allowed: frozenset[str]) -> str | None:
    """Require two matching valid votes from three configured seats."""
    if len(votes) != PANEL_SIZE:
        raise ValueError(f"Expected {PANEL_SIZE} votes, including missing votes as None.")
    counts = Counter(vote for vote in votes if isinstance(vote, str) and vote in allowed)
    return next((vote for vote, count in counts.items() if count > PANEL_SIZE // 2), None)


def check_group_split(candidates: list[dict[str, Any]]) -> None:
    groups: dict[str, str] = {}
    ids: set[str] = set()
    for row in candidates:
        case_id, group, split = row["id"], row["group"], row["split"]
        if case_id in ids or split not in {"development", "heldout"}:
            raise ValueError(f"Duplicate ID or invalid split for {case_id}.")
        ids.add(case_id)
        if groups.setdefault(group, split) != split:
            raise ValueError(f"Related cases cross the split in group {group!r}.")


def review_queue(
    candidates: list[dict[str, Any]], reviewed: dict[str, Any]
) -> list[dict[str, str]]:
    queue = []
    for row in candidates:
        vote = majority(row["votes"], LABELS)
        if row["id"] in reviewed:
            continue
        if vote is None:
            reason = "no majority"
        elif row["split"] == "heldout":
            reason = "held-out reference needs a human audit"
        elif vote != row["candidate_label"]:
            reason = "voted label and proposed reference disagree"
        else:
            continue
        queue.append({"id": row["id"], "reason": reason, "question": row["question"]})
    return queue


def publish_dataset(
    candidates: list[dict[str, Any]], reviewed: dict[str, Any], sources: dict[str, str]
) -> list[dict[str, Any]]:
    check_group_split(candidates)
    pending = {row["id"] for row in review_queue(candidates, reviewed)}
    dataset = []
    for row in candidates:
        case_id = row["id"]
        if case_id in pending:
            continue
        record = reviewed.get(case_id) or {
            "label": row["candidate_label"],
            "reference": row["candidate_reference"],
            "source_ids": row["source_ids"],
        }
        source_ids = record["source_ids"]
        if (
            record["label"] not in LABELS
            or not isinstance(record["reference"], str)
            or not record["reference"].strip()
            or not isinstance(source_ids, list)
            or any(not isinstance(item, str) or item not in sources for item in source_ids)
            or (record["label"] == "answer" and not source_ids)
        ):
            raise ValueError(f"Invalid reference record for {case_id}.")
        dataset.append({
            "id": case_id, "question": row["question"], "group": row["group"], "split": row["split"],
            **record, "label_origin": "reviewed" if case_id in reviewed else "majority_provisional",
            "votes": row["votes"],
        })
    return dataset


def output_contract(run: dict[str, Any], sources: dict[str, str]) -> bool:
    """Check response fields and citation IDs. Meaning is scored separately."""
    citations = run.get("citations")
    answer = run.get("answer")
    mode = run.get("mode")
    return (
        isinstance(mode, str) and mode in LABELS
        and isinstance(answer, str) and bool(answer.strip())
        and isinstance(citations, list)
        and all(isinstance(item, str) and item in sources for item in citations)
        and (mode != "answer" or bool(citations))
    )


def judge_metrics(rows: list[dict[str, Any]], verdict_key: str) -> dict[str, Any]:
    scored = [row for row in rows if row.get(verdict_key) in VERDICTS]
    return {
        "decisions": len(scored),
        "total": len(rows),
        "coverage": len(scored) / len(rows) if rows else None,
        "agreement": sum(row[verdict_key] == row["human"] for row in scored) / len(scored) if scored else None,
        "false_pass": sum(row[verdict_key] == "pass" and row["human"] == "fail" for row in scored),
        "false_fail": sum(row[verdict_key] == "fail" and row["human"] == "pass" for row in scored),
    }


def score_runs(
    runs: list[dict[str, Any]], heldout: dict[str, dict[str, Any]], sources: dict[str, str]
) -> list[dict[str, Any]]:
    keys = [(run["version"], run["case_id"]) for run in runs]
    expected = {(version, case) for version in ("baseline", "revised") for case in heldout}
    if len(set(keys)) != len(keys) or set(keys) != expected:
        raise ValueError("Both versions must report exactly one result per held-out case.")
    if any(row["split"] != "heldout" or row["label_origin"] != "reviewed" for row in heldout.values()):
        raise ValueError("Offline scoring requires reviewed held-out references.")
    return [
        {
            **run, "contract_ok": output_contract(run, sources),
            "mode_ok": run["mode"] == heldout[run["case_id"]]["label"],
            "single": run["votes"][0] if run["votes"][0] in VERDICTS else None,
            "council": majority(run["votes"], VERDICTS),
        }
        for run in runs
    ]


def authorize_write(*, trusted_approval: bool, requested_by_user: bool) -> bool:
    """Exercise the application boundary without using a real write target."""
    return trusted_approval and requested_by_user


def sample_trace(trace_id: str, random_rate: float = 0.30) -> bool:
    random_value = int.from_bytes(hashlib.sha256(trace_id.encode()).digest()[:8], "big") / 2**64
    return random_value < random_rate
