# UDLLM Laboratory Pack

This folder contains seven laboratories for the course **Understanding and Developing Large Language Models**. The laboratories treat an LLM as one component in a software system. Students work with explicit contracts, retrieval, tools, state, interoperability, evaluation, and operational controls.

The reusable package tests run without an API key or model download. Laboratory 3's hands-on vector-indexing and generation sections additionally require a local embedding model and chat model served by LM Studio. Other labs can use an OpenAI-compatible endpoint provided by LM Studio, Ollama, vLLM, or a hosted service.

## Laboratory sequence

| Lab | Subject | Main artifact |
|---:|---|---|
| 1 | Self-hosted SLMs, model clients, and structured output | A validated request classifier |
| 2 | Chains, graphs, agents, and safe tools | A tool-using assistant with an application approval boundary |
| 3 | Embeddings, Chroma vector search, RAG, and prompt techniques | A cited question-answering system with visible prompt transcripts and retrieval evaluation |
| 4 | Short-term and long-term memory | A checkpointed conversation, durable fact store, and linked memory wiki |
| 5 | Model Context Protocol | An MCP server with tools, a resource, and a prompt |
| 6 | Evaluation and red teaming | A regression suite and a small threat model |
| 7 | Production readiness | A traced service with budgets, fallbacks, and a load check |

## Supported environment

- Python 3.12 is the reference version.
- Python 3.10–3.14 should work.
- macOS, Linux, and Windows are supported.
- A GPU is not required for the default exercises.

## Installation

Create one environment for the complete lab pack.

### macOS or Linux

```bash
cd Labs_2026
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev,agents]"
python -m scripts.check_environment
pytest
jupyter lab
```

### Windows PowerShell

```powershell
cd Labs_2026
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev,agents]"
python -m scripts.check_environment
pytest
jupyter lab
```

The same dependencies—including ChromaDB for Lab 3—are exposed through `requirements.txt` for environments that require it:

```bash
python -m pip install -r requirements.txt
```

For an exact reproduction of the environment used to validate this release:

```bash
python -m pip install -r requirements-lock.txt
```

`requirements.txt` includes the notebook, test, and Lab 2 agent-framework dependencies. `requirements-lock.txt` is the core reference-validation environment; it does not yet include the optional LangChain/LangGraph stack. Installing `.[dev,agents]` (or `requirements.txt`) is required for Lab 2. Refresh the lock file after validating the complete agent-enabled environment.

## Optional live model

Copy `.env.example` to `.env` or export the variables in the shell. The code does not load `.env` automatically; this avoids hidden configuration during assessment.

```bash
export UDLLM_MODEL_BACKEND=openai-compatible
export UDLLM_MODEL_BASE_URL=http://localhost:1234/v1
export UDLLM_MODEL_NAME=your-loaded-model-name
export UDLLM_MODEL_API_KEY=local-development
```

Use `UDLLM_MODEL_BACKEND=mock` to return to the deterministic backend. The tests always use the deterministic backend and never make network calls.

## Standard commands

Run all tests:

```bash
pytest
```

Run one laboratory:

```bash
pytest lab03_rag/tests
python -m lab03_rag.evaluate
jupyter lab Lab03/L3.ipynb
```

Run the environment check:

```bash
python -m scripts.check_environment
```

## Academic use

Each released notebook lab contains:

- a student handout in `README.md`;
- a Jupyter notebook for the guided laboratory session;
- a runnable reference implementation;
- public tests that specify the minimum contract;
- an instructor note with timing, expected results, and common difficulties;
- a small dataset that can be inspected in class.

The supplied implementation is a working baseline, not the complete assessed submission. Students extend it through the tasks identified in each handout and add tests for their changes.

## Submission convention

Use one private repository per student for laboratories. Submit an annotated Git tag after each session:

```bash
git tag -a lab-01 -m "UDLLM Lab 1"
git push origin lab-01
```

The assessed version is the commit referenced by the tag. Later changes on `main` do not alter the submitted version.

## Data and secrets

- Never commit API keys, access tokens, personal student data, or private course records.
- All included names and records are fictional.
- Model inputs and outputs may contain personal data. Do not send sensitive material to a hosted provider without an approved data-handling basis.
- Treat model output and retrieved text as untrusted input.
