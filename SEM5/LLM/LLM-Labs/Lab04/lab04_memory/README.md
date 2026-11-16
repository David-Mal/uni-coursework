# Laboratory 4: Short-term and long-term memory

The guided entry point is `L4.ipynb`. For students, place `pyproject.toml`, `requirements.txt`, `lab04_memory/`, `udllm_labkit/`, and `scripts/` in `Labs/Week7-8/`. The notebook may sit directly in that folder or in its `Lab04/` subfolder; the instructor's source copy uses the latter layout. The notebook uses a fictional project adviser to separate three things often conflated as “memory”: one conversation's checkpointed state, selected facts shared across conversations, and independent source documents.

## Preparation

From `Labs/Week7-8`:

```bash
python -m pip install -e ".[dev,agents]"
jupyter lab L4.ipynb  # or Lab04/L4.ipynb if you kept the Lab04 folder
```

The notebook can install the same dependencies from its first code cell. All core sections run without an API key or model server. For the optional live extraction and answer comparison, load a chat SLM in LM Studio and start its OpenAI-compatible server on `http://localhost:1234/v1`; select its model ID in the notebook if needed.

## What students do

1. Inspect a LangGraph conversation state saved in a SQLite checkpointer; show that another thread starts without that history.
2. Compare full history with a bounded prompt window and identify a lost early constraint.
3. Save a selected, sourced project fact in a separate SQLite store, then recall it in a new thread for the same fictional team without leaking another team's facts.
4. Correct a stale fact and inspect current state and revision history.
5. Optionally ask the local SLM to propose a memory update and compare it with the curated fact; model output is not committed automatically.
6. Create and maintain a small linked Markdown wiki from the same facts. Inspect links, backlinks, and broken-link checks; review an SLM-proposed revision when the local model is available.
7. Add tests for recall, correction, isolation, summary/retrieval, and erasure.

The source data is in `lab04_memory/data/project_updates.jsonl`. The generated SQLite files and wiki are under `generated/` next to the notebook; they are local exercise artifacts, not materials to upload. The wiki is a small proof of concept inspired by [Karpathy's LLM Wiki proposal](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f), not an additional product or service to install. A graph-memory platform is a discussion extension, not a prerequisite.

## Reproducible checks

```bash
pytest lab04_memory/tests
```

The public tests do not call LM Studio. For a fresh notebook run, use a new `generated/` directory next to the notebook or a new thread ID. Existing data is never automatically deleted by the notebook.

## Submission

Commit the notebook, `lab04_memory` code and tests, and a short `report.md`. Create the annotated tag `lab-04`. In the report, distinguish measured memory-system correctness from any qualitative local-SLM answer comparison. Do not commit the generated databases, wiki, private messages, or model logs.
