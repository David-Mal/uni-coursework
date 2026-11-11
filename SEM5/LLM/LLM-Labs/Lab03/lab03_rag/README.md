# Laboratory 3: Embeddings, vector search, and prompt techniques

The guided entry point is [`Lab03/L3.ipynb`](../Lab03/L3.ipynb). It uses a local embedding model through LM Studio, persistent ChromaDB storage, and a locally served chat SLM. The notebook then runs prompt variants from the course one by one while showing every system/user message and each assistant response.

## Prepare the environment

From `Labs_2026`, install the course notebook dependencies:

```bash
python -m pip install -e ".[dev]"
```

In LM Studio, download and load the embedding model `text-embedding-nomic-embed-text-v1.5` and a chat SLM. Start the local server on port `1234`. If you use a different embedding model identifier, update `EMBEDDING_MODEL` in the notebook. The notebook reports the model IDs visible at `/v1/models`.

## What students do

1. Load and deduplicate the course documents, then inspect their chunks and source metadata.
2. Generate real vectors using LM Studio's OpenAI-compatible embeddings endpoint.
3. Upsert the vectors, text, and metadata into a persistent Chroma collection. Stable IDs make reruns idempotent; the notebook does not delete or reset the database.
4. Embed a question and inspect the nearest chunks returned by Chroma.
5. Hold the question, retrieved evidence, and output format fixed for a multi-part advising task about project milestone 3. Run five prompt techniques—zero-shot baseline, few-shot, evidence-focused RAG instructions, question decomposition, and self-reflection—sequentially. The notebook shows each `system`, `user`, and `assistant` message.
6. Compare four RAG architectures: basic retrieve-then-answer, HyDE, corrective RAG with one retry, and agentic RAG with at most two read-only searches. Diagrams and role-labelled transcripts show how the same SLM can act as answerer, hypothetical-document writer, evidence grader, query rewriter, or controller. The hypothetical text is never treated as evidence.
7. Evaluate Chroma hit rate at 1 and 3 on the fixed labelled questions, inspect unanswerable-query neighbours, and probe an unsupported question.
8. Compare answer grounding, citations, number of model calls, and latency across techniques and architectures.

The Chroma database is created at `Lab03/chroma_db/` when the embedding model is available. It is a generated local artifact and does not need to be uploaded with the notebook. Keep the source data and notebook; students rebuild the collection during the lab.

## Package baseline and assessment

The reusable `lab03_rag` package retains a deterministic lexical baseline for automated tests and reference metrics. Students should compare it with semantic vector retrieval, not mistake it for the Chroma implementation.

```bash
pytest lab03_rag/tests
python -m lab03_rag.evaluate
```

The notebook's report checklist asks students to record model configuration, chunking and retrieval settings, prompt transcripts, architecture role outputs, model-call cost, Chroma retrieval evaluation, and observed failures. The architecture demonstrations are small proof-of-concepts, not production systems; do not claim a technique is generally better from one question.

## Submission

Submit the notebook and a short `report.md` in the student's private Git repository. Do not commit API keys, private data, or the generated Chroma database unless requested by the instructor. Create the tag `lab-03` for the submitted version.
