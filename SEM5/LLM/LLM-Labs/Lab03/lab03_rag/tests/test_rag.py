from udllm_labkit.retrieval import deduplicate_documents, load_documents

from lab03_rag.evaluate import evaluate
from lab03_rag.rag import DATA_DIRECTORY, answer_question, build_index


def test_duplicate_document_is_removed() -> None:
    documents = load_documents(DATA_DIRECTORY)
    unique = deduplicate_documents(documents)
    assert len(documents) == 4
    assert len(unique) == 3


def test_supported_answer_has_resolvable_citation() -> None:
    index = build_index()
    response = answer_question("When is the final project demonstrated?", index)
    assert response.citations
    assert response.citations[0] in response.answer
    assert any(result.chunk.citation == response.citations[0] for result in response.results)


def test_unsupported_answer_has_no_citation() -> None:
    response = answer_question("What is the campus parking fee?", build_index())
    assert response.citations == []
    assert "not contain enough evidence" in response.answer


def test_reference_retrieval_metrics() -> None:
    metrics = evaluate()
    assert metrics["hit_rate_at_3"] == 1.0
    assert metrics["refusal_accuracy"] == 1.0

