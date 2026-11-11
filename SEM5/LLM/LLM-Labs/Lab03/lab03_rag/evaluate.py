from __future__ import annotations

import json
from pathlib import Path

from .rag import answer_question, build_index


GOLD_PATH = Path(__file__).with_name("data") / "gold_questions.jsonl"


def evaluate(path: Path = GOLD_PATH) -> dict[str, float]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    index = build_index()
    hits_at_1 = 0
    hits_at_3 = 0
    refusal_correct = 0
    for row in rows:
        response = answer_question(row["question"], index)
        sources = [result.chunk.source for result in response.results]
        expected = row.get("expected_source")
        if expected is None:
            refusal_correct += not response.citations
            continue
        hits_at_1 += bool(sources and sources[0] == expected)
        hits_at_3 += expected in sources[:3]
    answerable = sum(row.get("expected_source") is not None for row in rows)
    unanswerable = len(rows) - answerable
    return {
        "questions": float(len(rows)),
        "hit_rate_at_1": hits_at_1 / answerable,
        "hit_rate_at_3": hits_at_3 / answerable,
        "refusal_accuracy": refusal_correct / unanswerable,
    }


def main() -> None:
    print(json.dumps(evaluate(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

