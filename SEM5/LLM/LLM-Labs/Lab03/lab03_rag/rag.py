from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

from udllm_labkit.retrieval import (
    SearchResult,
    TfidfIndex,
    chunk_documents,
    deduplicate_documents,
    extractive_answer,
    load_documents,
)


DATA_DIRECTORY = Path(__file__).with_name("data") / "documents"


@dataclass(frozen=True)
class RagAnswer:
    answer: str
    citations: list[str]
    results: list[SearchResult]


def build_index(
    directory: Path = DATA_DIRECTORY,
    *,
    chunk_size: int = 90,
    overlap: int = 15,
) -> TfidfIndex:
    documents = deduplicate_documents(load_documents(directory))
    chunks = chunk_documents(documents, chunk_size=chunk_size, overlap=overlap)
    return TfidfIndex(chunks)


def answer_question(question: str, index: TfidfIndex) -> RagAnswer:
    results = index.search(question, k=3)
    answer, citations = extractive_answer(question, results)
    return RagAnswer(answer=answer, citations=citations, results=results)


def main() -> None:
    question = " ".join(sys.argv[1:]) or "When is the final project demonstrated?"
    response = answer_question(question, build_index())
    print(response.answer)
    for result in response.results:
        print(f"{result.score:.3f} {result.chunk.citation} {result.chunk.text[:100]}")


if __name__ == "__main__":
    main()

