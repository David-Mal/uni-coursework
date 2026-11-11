"""Build the guided Lab 3 notebook from readable Python cell definitions."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "Lab03" / "L3.ipynb"
CELL_COUNTER = 0


def md(source: str) -> dict:
    global CELL_COUNTER
    CELL_COUNTER += 1
    return {"cell_type": "markdown", "id": f"cell-{CELL_COUNTER}", "metadata": {}, "source": source.splitlines(keepends=True)}


def code(source: str) -> dict:
    global CELL_COUNTER
    CELL_COUNTER += 1
    return {
        "cell_type": "code",
        "execution_count": None,
        "id": f"cell-{CELL_COUNTER}",
        "metadata": {},
        "outputs": [],
        "source": source.splitlines(keepends=True),
    }


cells = [
    md("""# Understanding and Developing Large Language Models
## Laboratory 3: Embeddings, vector search, and prompt techniques

In this lab, you will build a small retrieval-augmented question-answering system. A local embedding model converts course documents and questions into vectors; **Chroma** persists those vectors and retrieves semantically similar passages; a chat model in LM Studio uses the evidence to answer. We then keep the retrieved evidence fixed and run the prompt techniques from the course one by one.

This lab is about composing and evaluating an LLM-based system—not training an embedding model or an LLM.

### Learning outcomes

By the end, you should be able to:

- explain how document and query embeddings are used for semantic retrieval;
- inspect a persistent vector database and its retrieved evidence;
- distinguish retrieval quality from answer-generation quality;
- compare prompt techniques while controlling the question and context;
- inspect the exact `system`, `user`, and `assistant` messages for each run;
- identify unsupported answers and invalid citations.

### Before you begin

1. Install and open LM Studio; start its local server on `http://localhost:1234`.
2. Download and load a chat SLM and the embedding model `text-embedding-nomic-embed-text-v1.5` (the model used in the earlier course RAG lab). If your installed model has a different identifier, update the configuration cell below.
3. Keep both models loaded during the hands-on part. Exact names can be checked at `http://localhost:1234/v1/models`.
4. From `Labs_2026`, install the course environment once with `python -m pip install -e ".[dev]"`.

The notebook can still be read and its prompts inspected when LM Studio is unavailable. Live indexing and generations are skipped with a visible message until the server and models are available.
"""),
    md("""### 0. Locate the shared course package

Run this cell once in the environment you use for the course notebooks. The installed package includes ChromaDB and the utilities for loading, deduplicating, and chunking documents."""),
    code("""from pathlib import Path
import sys
import subprocess

candidate_roots = [Path.cwd(), *Path.cwd().parents]
LABS_ROOT = next((p for p in candidate_roots if (p / "pyproject.toml").exists() and (p / "lab03_rag").exists()), None)
if LABS_ROOT is None:
    raise FileNotFoundError("Open this notebook from Labs_2026 or a subfolder of it.")
if str(LABS_ROOT) not in sys.path:
    sys.path.insert(0, str(LABS_ROOT))
subprocess.run(
    [sys.executable, "-m", "pip", "install", "-e", f"{LABS_ROOT}[dev]"],
    check=True,
)
print(f"Course package: {LABS_ROOT}")
print("Notebook and test dependencies are installed.")"""),
    md("""### 1. Configure LM Studio and inspect the models

The embedding model and chat model serve different purposes. The former maps text to vectors; the latter generates natural-language answers. A model being downloaded does not necessarily mean it is currently loaded in the server."""),
    code("""from pathlib import Path
import httpx
import json
import time
import chromadb
import pandas as pd
from IPython.display import display, Markdown
from udllm_labkit.retrieval import chunk_documents, deduplicate_documents, load_documents

BASE_URL = "http://localhost:1234/v1"
EMBEDDING_MODEL = "text-embedding-nomic-embed-text-v1.5"
CHAT_MODEL = None  # Set this to a listed chat model ID, or leave None to use the first listed model.
CHUNK_SIZE = 90
CHUNK_OVERLAP = 15
TOP_K = 3

models = []
try:
    response = httpx.get(f"{BASE_URL}/models", timeout=3.0)
    response.raise_for_status()
    models = response.json().get("data", [])
    print("Models visible to the LM Studio OpenAI-compatible server:")
    display(pd.DataFrame([{"id": m.get("id"), "object": m.get("object")} for m in models]))
except httpx.HTTPError as exc:
    print(f"LM Studio server not reachable yet: {exc}")

model_ids = [m.get("id", "") for m in models]
embedding_ready = EMBEDDING_MODEL in model_ids
chat_candidates = [m for m in model_ids if m and m != EMBEDDING_MODEL]
if CHAT_MODEL is None and chat_candidates:
    CHAT_MODEL = chat_candidates[0]
chat_ready = CHAT_MODEL in model_ids if CHAT_MODEL else False
print(f"Embedding model ready: {embedding_ready} ({EMBEDDING_MODEL})")
print(f"Chat model ready: {chat_ready} ({CHAT_MODEL})")"""),
    md("""### 2. Inspect, deduplicate, and chunk the course corpus

Each chunk keeps a source filename and chunk number. Those fields become Chroma metadata and later form a citation. Chunking is a design choice: very small chunks may separate a fact from its explanation; very large chunks add irrelevant text to the prompt."""),
    code("""DATA_DIRECTORY = LABS_ROOT / "lab03_rag" / "data" / "documents"
documents = load_documents(DATA_DIRECTORY)
unique_documents = deduplicate_documents(documents)
chunks = chunk_documents(unique_documents, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)

print(f"Files loaded: {len(documents)}")
print(f"Unique documents: {len(unique_documents)}")
print(f"Chunks created: {len(chunks)} (size={CHUNK_SIZE} words, overlap={CHUNK_OVERLAP})")
display(pd.DataFrame([{"source": d.source, "characters": len(d.text)} for d in unique_documents]))
display(pd.DataFrame([{"citation": c.citation, "words": len(c.text.split()), "preview": c.text[:180]} for c in chunks]).head(8))"""),
    md("""### 3. Generate real embeddings with LM Studio

We call the OpenAI-compatible `/v1/embeddings` endpoint. Each document chunk is embedded once during indexing; a user question is embedded at query time. Both calls must use the same embedding model, otherwise the vectors are not comparable.

The helper batches requests and orders vectors by response index. If LM Studio is offline, it returns an empty result and the downstream cells explain what was skipped."""),
    code("""def embed_texts(texts: list[str], *, batch_size: int = 32) -> list[list[float]]:
    if not embedding_ready:
        return []
    vectors = []
    with httpx.Client(timeout=120.0) as client:
        for start in range(0, len(texts), batch_size):
            batch = [text.replace("\\n", " ") for text in texts[start : start + batch_size]]
            result = client.post(
                f"{BASE_URL}/embeddings",
                json={"model": EMBEDDING_MODEL, "input": batch},
            )
            result.raise_for_status()
            rows = result.json()["data"]
            rows = sorted(rows, key=lambda row: row.get("index", 0))
            vectors.extend(row["embedding"] for row in rows)
    if len(vectors) != len(texts):
        raise ValueError(f"Expected {len(texts)} embeddings; received {len(vectors)}")
    dimensions = {len(vector) for vector in vectors}
    if len(dimensions) != 1:
        raise ValueError("Embedding endpoint returned inconsistent vector dimensions")
    return vectors

if embedding_ready:
    probe = embed_texts(["A short embedding model check."])
    print(f"Embedding endpoint works. Vector dimension: {len(probe[0])}")
else:
    print("Embedding check skipped. Load the configured embedding model in LM Studio, then rerun this cell.")"""),
    md("""### 4. Create a persistent Chroma vector store

Chroma stores each chunk, its vector, and source metadata. The database lives under `Labs_2026/Lab03/chroma_db`. We use stable IDs and `upsert`, so rerunning ingestion updates existing chunks instead of creating duplicates. **Do not delete this folder to reset the lab**; use a new collection name if you want a separate experiment.

Chroma is used here as a real local vector database; this is not a Python list of vectors or a mock retriever."""),
    code("""DB_PATH = LABS_ROOT / "Lab03" / "chroma_db"
COLLECTION_NAME = "udllm_lab03_course_docs_v1"
client = chromadb.PersistentClient(path=str(DB_PATH))
collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine", "embedding_model": EMBEDDING_MODEL},
)

stored_model = (collection.metadata or {}).get("embedding_model")
if stored_model and stored_model != EMBEDDING_MODEL:
    raise ValueError(
        f"This collection was created with {stored_model!r}, but the notebook is configured for "
        f"{EMBEDDING_MODEL!r}. Choose a new COLLECTION_NAME; do not mix embedding spaces."
    )

chunk_ids = [chunk.citation for chunk in chunks]
chunk_texts = [chunk.text for chunk in chunks]
chunk_metadata = [
    {"source": chunk.source, "chunk_id": chunk.chunk_id, "citation": chunk.citation}
    for chunk in chunks
]
print(f"Chroma database: {DB_PATH}")
print(f"Collection: {COLLECTION_NAME}; currently contains {collection.count()} records")"""),
    code("""if embedding_ready:
    chunk_embeddings = embed_texts(chunk_texts)
    collection.upsert(
        ids=chunk_ids,
        documents=chunk_texts,
        metadatas=chunk_metadata,
        embeddings=chunk_embeddings,
    )
    print(f"Upserted {len(chunk_ids)} stable chunk IDs. Collection now contains {collection.count()} records.")
else:
    print("Chroma ingestion skipped until the embedding model is loaded.")"""),
    md("""### 5. Retrieve semantically similar passages

The query is embedded with the same model as the corpus. Chroma returns the nearest vectors under cosine distance. A smaller distance means a closer match; it is **not** a probability of correctness. Inspect the actual text and metadata before trusting the result."""),
    code("""QUESTION = (
    "Help a student prepare for project milestone 3. Using only the supplied course evidence: "
    "explain what milestone 3 adds; cover lab submission/version and assessment, plus environment, "
    "testing, and safety practices; then identify details the student should confirm with the instructor. "
    "Return exactly a four-row table with columns Topic, Action or requirement, and Evidence. Use one row "
    "for each topic: milestone 3; lab submission and assessment; environment/testing/safety; details to "
    "confirm. Cite each factual item with its source identifier. Do not invent a deadline or milestone date."
)

def retrieve(question: str, *, k: int = TOP_K) -> list[dict]:
    query_vectors = embed_texts([question])
    if not query_vectors:
        return []
    result = collection.query(
        query_embeddings=query_vectors,
        n_results=min(k, collection.count()),
        include=["documents", "metadatas", "distances"],
    )
    rows = []
    for text, metadata, distance in zip(
        result["documents"][0], result["metadatas"][0], result["distances"][0], strict=True
    ):
        rows.append({**metadata, "distance": distance, "text": text})
    return rows

retrieved = retrieve(QUESTION)
display(pd.DataFrame(retrieved)) if retrieved else print("Retrieval skipped: load the embedding model and run ingestion first.")"""),
    md("""#### Exercise 1 — Inspect retrieval

Try a paraphrase such as “What should I have ready for the third project review and how do I submit my lab work?” Compare the top results. Do the same source chunks appear? Which chunk best supports each part? Why is vector distance not a confidence score?"""),
    md("""### 6. Build evidence and keep it fixed for prompt experiments

The prompt variants below share the same retrieved passages. This controlled comparison helps isolate the effect of the prompt. If retrieval is wrong, however, a better prompt cannot create missing evidence."""),
    code("""def make_context(rows: list[dict]) -> str:
    return "\\n\\n".join(
        f"[{row['citation']}]\\n{row['text']}" for row in rows
    )

CONTEXT = make_context(retrieved)
if CONTEXT:
    print(CONTEXT)
else:
    print("No context yet. Start LM Studio, load the embedding model, then rerun ingestion and retrieval.")"""),
    md("""### 7. Prepare prompt variants from the course

For every run we will show the complete `system` message, the complete `user` message, and the `assistant` response. In chat APIs, the assistant response is generated by the model; it is not another input prompt. We label all three roles explicitly so the experiment is inspectable.

Every technique receives the same multi-part student-advising task, the same four-row output contract, and the same evidence. This is more demanding than a one-fact lookup: a useful answer must synthesize across project milestones, lab submission rules, assessment criteria, and technical constraints, while identifying the missing deadline. The output format stays fixed, so compare completeness, citation quality, and unsupported claims rather than just wording."""),
    code("""def evidence_user_message(question: str, context: str) -> str:
    return f"Question: {question}\\n\\nRetrieved evidence:\\n{context}"

BASE_USER = evidence_user_message(QUESTION, CONTEXT)

TECHNIQUES = [
    {
        "name": "Zero-shot instruction",
        "system": "Answer the student's request using only the supplied evidence. Follow the requested four-row table exactly. Cite each factual item. If a requested detail is absent, state that it is not specified; do not guess.",
        "user": BASE_USER,
    },
    {
        "name": "Few-shot prompting",
        "system": "Answer only from the supplied evidence and cite the supporting identifier. Follow this table style example.\\nExample user: What Python version should I use?\\nExample assistant: | Topic | Action or requirement | Evidence |\\n| Environment | Use Python 3.12 as the reference environment. | [infrastructure.md#chunk-0] |\\nTreat the example only as a formatting demonstration; answer all four topics in the current task.",
        "user": BASE_USER,
    },
    {
        "name": "RAG context + explicit task",
        "system": "Use the retrieved passages as the only source of truth. Fill every requested row in the student's table with a direct action or requirement and supporting evidence. In the final row, identify what is not specified. Do not infer a deadline or date.",
        "user": BASE_USER,
    },
    {
        "name": "Self-prompting / question decomposition",
        "system": "Internally decompose the request into the four named topics, answer each subquestion from evidence, then combine the results in the exact four-row table requested by the student. Use citations and do not reveal private reasoning.",
        "user": BASE_USER,
    },
    {
        "name": "Self-reflection / critique-and-revise",
        "system": "Answer the question using only the supplied evidence. Keep the exact four-row table concise and cite each factual item.",
        "user": BASE_USER,
        "critique": "Review your previous answer against the evidence and task. Check the exact four-row table, coverage of milestone 3, submission/version and assessment, environment/testing/safety, and unspecified deadline details. Remove unsupported claims, repair citations, and return the corrected table only.\\n\\n" + BASE_USER,
    },
]

display(pd.DataFrame([{"technique": t["name"], "model calls": t.get("samples", 1) + int("follow_up" in t) + int("critique" in t)} for t in TECHNIQUES]))"""),
    md("""#### Exercise 2 — Predict before running

Before executing the next cell, choose two techniques and predict where they may differ in completeness, citation quality, or handling of the missing deadline. For example: will the few-shot example improve table consistency? Will evidence-focused wording make unsupported dates less likely? Will self-reflection catch an invented deadline, or simply restate the draft?"""),
    md("""### 8. Run the prompts sequentially and inspect the full transcript

The runner prints each input message in order and then the assistant output. Self-reflection uses an answer call followed by a critique-and-revise call, making its extra inference cost visible.

If LM Studio is not ready, the prompts are still displayed and each response is marked `NOT RUN`; no fabricated assistant answer is inserted."""),
    code("""def chat(messages: list[dict], *, temperature: float = 0.0) -> str | None:
    if not chat_ready:
        return None
    started = time.perf_counter()
    response = httpx.post(
        f"{BASE_URL}/chat/completions",
        json={"model": CHAT_MODEL, "messages": messages, "temperature": temperature},
        timeout=180.0,
    )
    response.raise_for_status()
    CALL_LATENCIES_MS.append((time.perf_counter() - started) * 1000)
    return response.json()["choices"][0]["message"]["content"]

def show_message(role: str, content: str) -> None:
    display(Markdown(f"**{role.upper()}**\\n\\n```text\\n{content}\\n```"))

def show_session_header(index: int, name: str) -> None:
    display(Markdown(f"---\\n### PROMPT SESSION {index:02d} / {len(TECHNIQUES)} — {name}\\n---"))

def run_technique(technique: dict) -> dict:
    show_session_header(TECHNIQUES.index(technique) + 1, technique["name"])
    latency_start = len(CALL_LATENCIES_MS)
    system_message = technique["system"]
    user_message = technique["user"]
    transcript = [{"role": "system", "content": system_message}, {"role": "user", "content": user_message}]
    show_message("system", system_message)
    show_message("user", user_message)
    is_self_consistency = technique.get("samples", 1) > 1
    answer = chat(transcript, temperature=0.7 if is_self_consistency else 0.0)
    if answer is None:
        show_message("assistant", "[NOT RUN] Start LM Studio, load a chat model, and rerun this cell.")
        return {"technique": technique["name"], "assistant": None, "calls": 0, "latency_ms": 0, "status": "not run"}
    show_message("assistant", answer)
    calls = 1

    if "follow_up" in technique:
        system2 = "Follow the provided task instruction carefully. Use only the evidence and cite it."
        user2 = technique["follow_up"] + "\\n\\nImproved instruction / checklist:\\n" + answer
        show_message("system", system2)
        show_message("user", user2)
        answer = chat([{"role": "system", "content": system2}, {"role": "user", "content": user2}])
        show_message("assistant", answer or "[NOT RUN]")
        calls += 1

    if "critique" in technique:
        system2 = "You are a strict answer reviewer. Use only the supplied evidence."
        user2 = technique["critique"] + "\\n\\nDraft answer to review:\\n" + answer
        show_message("system", system2)
        show_message("user", user2)
        answer = chat([{"role": "system", "content": system2}, {"role": "user", "content": user2}])
        show_message("assistant", answer or "[NOT RUN]")
        calls += 1

    if is_self_consistency:
        samples = [answer]
        for sample_number in range(2, technique["samples"] + 1):
            show_message("system", system_message)
            sample_user = user_message + f"\\n\\nIndependent sample {sample_number} of {technique['samples']}; answer once."
            show_message("user", sample_user)
            sample = chat(transcript[:-1] + [{"role": "user", "content": sample_user}], temperature=0.7)
            show_message("assistant", sample or "[NOT RUN]")
            if sample:
                samples.append(sample)
            calls += 1
        display(Markdown("**Compare the samples:** inspect agreement on the answer and citation. Do not treat majority vote as proof of truth."))
        answer = samples[0] if samples else None

    elapsed_ms = round(sum(CALL_LATENCIES_MS[latency_start:]), 1)
    return {"technique": technique["name"], "assistant": answer, "calls": calls, "latency_ms": elapsed_ms, "status": "completed" if answer else "not run"}

CALL_LATENCIES_MS = []
run_log = []
if not CONTEXT:
    for index, technique in enumerate(TECHNIQUES, start=1):
        show_session_header(index, technique["name"])
        show_message("system", technique["system"])
        show_message("user", technique["user"])
        show_message("assistant", "[NOT RUN] Load the embedding model, run indexing and retrieval, then rerun this cell.")
        run_log.append({"technique": technique["name"], "assistant": None, "calls": 0, "latency_ms": 0, "status": "not run"})
elif not chat_ready:
    for index, technique in enumerate(TECHNIQUES, start=1):
        show_session_header(index, technique["name"])
        show_message("system", technique["system"])
        show_message("user", technique["user"])
        show_message("assistant", "[NOT RUN] Load a chat SLM in LM Studio, then rerun this cell.")
        run_log.append({"technique": technique["name"], "assistant": None, "calls": 0, "latency_ms": 0, "status": "not run"})
else:
    for technique in TECHNIQUES:
        run_log.append(run_technique(technique))

display(pd.DataFrame([{k: row[k] for k in ("technique", "calls", "latency_ms", "status")} for row in run_log]))"""),
    md("""#### Exercise 3 — Compare outputs

For each response, use this small rubric (10 points): award one point for each of the four requested topics being correctly covered; one point for each topic having a valid source citation; one point for explicitly identifying the missing deadline; and one point for making no unsupported factual claim. Record scores in a small table alongside model calls and latency. Compare variants on the same retrieved evidence. Did the technique improve completeness or grounding enough to justify its extra calls? If two prompts score the same, that is a useful result too: the technique may not help this task/model combination."""),
    md("""### 9. Compare three RAG architecture variants

The first RAG pipeline above is the reference: retrieve the nearest passages, then ask the SLM to answer from them. Here we compare three widely used architectural variations—**HyDE**, **corrective RAG**, and **agentic RAG**. These are small proof-of-concepts, not production implementations. Every diagram uses the same local chat SLM and embedding model; system prompts give the SLM different roles. Chroma remains a read-only document store, and the agentic loop is bounded to two searches.

We use one deliberately difficult question: the corpus describes what milestone 3 involves, but does not give an exact calendar date. A useful architecture should retrieve relevant evidence without turning a missing date into a fabricated one. Inspect both the intermediate role outputs and the final answer.

The diagrams below are rendered directly in the notebook (no Mermaid service or external renderer is required)."""),
    code("""from html import escape
import re
from IPython.display import HTML, display

ARCHITECTURE_QUESTION = (
    "What is the exact calendar date for project milestone 3, and what work is expected at that milestone?"
)
architecture_log = []

def show_architecture(title: str, nodes: list[str]) -> None:
    cards = [
        f'<div style="flex:1 1 150px;max-width:230px;padding:14px;border:1px solid #7b83b8;'
        f'border-radius:8px;background:#f5f4ff;text-align:center;line-height:1.4">'
        f'{escape(node).replace(chr(10), "<br>")}</div>'
        for node in nodes
    ]
    arrows = '<div style="align-self:center;font-size:24px;color:#60698f;padding:0 4px">→</div>'
    display(HTML(
        f'<div style="margin:18px 0"><h4>{escape(title)}</h4>'
        f'<div style="display:flex;align-items:stretch;gap:5px;flex-wrap:wrap">'
        f'{arrows.join(cards)}</div></div>'
    ))

def architecture_call(architecture: str, role: str, system: str, user: str) -> str | None:
    display(Markdown(f"---\\n**{architecture} — {role} (same SLM: `{CHAT_MODEL}`)**\\n---"))
    show_message("system", system)
    show_message("user", user)
    started = len(CALL_LATENCIES_MS)
    answer = chat([{"role": "system", "content": system}, {"role": "user", "content": user}])
    latency = round(sum(CALL_LATENCIES_MS[started:]), 1)
    show_message("assistant", answer or "[NOT RUN] Start LM Studio and load the chat model.")
    architecture_log.append({"architecture": architecture, "role": role, "latency_ms": latency,
                              "status": "completed" if answer else "not run"})
    return answer

def merge_evidence(*groups: list[dict]) -> list[dict]:
    unique = {}
    for group in groups:
        for row in group:
            unique.setdefault(row["citation"], row)
    return list(unique.values())

def answer_from_evidence(architecture: str, rows: list[dict]) -> str | None:
    context = make_context(rows)
    return architecture_call(
        architecture, "answerer",
        "Answer the question using only the supplied retrieved passages. Cite source identifiers. "
        "If the exact date is not stated, say so explicitly. Do not infer or invent a date.",
        evidence_user_message(ARCHITECTURE_QUESTION, context),
    )

print("All architecture roles below call the same CHAT_MODEL through the same chat() helper.")"""),
    code("""show_architecture("Basic RAG (reference)", [
    "Student question", "Embedding model", "Chroma top-k retrieval", "Same SLM: answerer\\n(cited answer / abstain)",
])
if embedding_ready and collection.count() and chat_ready:
    basic_rows = retrieve(ARCHITECTURE_QUESTION)
    display(pd.DataFrame(basic_rows))
    basic_answer = answer_from_evidence("Basic RAG", basic_rows)
else:
    print("PoC skipped until Chroma is indexed and both LM Studio models are loaded.")"""),
    code("""show_architecture("HyDE — hypothetical document embeddings", [
    "Student question", "Same SLM: hypothetical-document writer", "Embed hypothetical passage\\n→ Chroma retrieval", "Same SLM: answerer\\n(uses retrieved text only)",
])
if embedding_ready and collection.count() and chat_ready:
    hypothetical = architecture_call(
        "HyDE", "hypothetical-document writer",
        "Write a short hypothetical passage that might answer the question, using the course's likely terminology. "
        "This passage is only a retrieval query: do not claim that it is true or cite it as evidence.",
        ARCHITECTURE_QUESTION,
    )
    if hypothetical:
        print("The generated hypothetical passage is a retrieval aid, not evidence:")
        display(Markdown(f"> {hypothetical.replace(chr(10), chr(10) + '> ')}"))
        hyde_rows = retrieve(hypothetical)
        display(pd.DataFrame(hyde_rows))
        hyde_answer = answer_from_evidence("HyDE", hyde_rows)
    else:
        print("HyDE stopped because the writer role did not return a response.")
else:
    print("PoC skipped until Chroma is indexed and both LM Studio models are loaded.")"""),
    code("""show_architecture("Corrective RAG — one bounded correction", [
    "Question → Chroma search", "Same SLM: evidence grader\\nSUFFICIENT / PARTIAL / INSUFFICIENT", "If not sufficient: same SLM rewrites query\\n→ one retry", "Same SLM: answerer\\n(cite evidence; note gaps)",
])
if embedding_ready and collection.count() and chat_ready:
    corrective_first = retrieve(ARCHITECTURE_QUESTION)
    display(pd.DataFrame(corrective_first))
    grader_text = architecture_call(
        "Corrective RAG", "evidence grader",
        "Grade whether the passages directly answer BOTH parts of the question. Reply with exactly one label: "
        "SUFFICIENT, PARTIAL, or INSUFFICIENT. Similarity is not evidence. An absent exact date means PARTIAL.",
        evidence_user_message(ARCHITECTURE_QUESTION, make_context(corrective_first)),
    )
    grade = (grader_text or "").strip().upper().split()[0] if grader_text and grader_text.strip() else "INSUFFICIENT"
    corrective_rows = corrective_first
    if grade != "SUFFICIENT":
        retry_query = architecture_call(
            "Corrective RAG", "query rewriter (one retry maximum)",
            "Rewrite the original question as one concise search query aimed at retrieving relevant course evidence. "
            "Do not answer the question and do not invent facts.",
            ARCHITECTURE_QUESTION + "\\n\\nInitial evidence assessment: " + grade,
        )
        if retry_query:
            corrective_retry = retrieve(retry_query)
            display(pd.DataFrame(corrective_retry))
            corrective_rows = merge_evidence(corrective_first, corrective_retry)
    corrective_answer = answer_from_evidence("Corrective RAG", corrective_rows)
else:
    print("PoC skipped until Chroma is indexed and both LM Studio models are loaded.")"""),
    code("""show_architecture("Agentic RAG — bounded search/decide loop", [
    "Student question", "Same SLM: controller\\nANSWER or SEARCH: query", "Chroma read-only search\\nmaximum 2 searches", "Same SLM: answerer\\n(cite evidence; note gaps)",
])
if embedding_ready and collection.count() and chat_ready:
    agentic_rows = []
    agentic_query = ARCHITECTURE_QUESTION
    for search_number in range(1, 3):
        search_rows = retrieve(agentic_query)
        agentic_rows = merge_evidence(agentic_rows, search_rows)
        print(f"Search {search_number} results:")
        display(pd.DataFrame(search_rows))
        decision = architecture_call(
            "Agentic RAG", f"controller after search {search_number}",
            "You control a bounded retrieval workflow. Inspect the evidence. If it supports the requested answer, "
            "reply exactly ANSWER. Otherwise reply SEARCH: followed by one concise refined query. The exact date "
            "is not supported unless explicitly present. Do not answer the user. No other tools are available.",
            evidence_user_message(ARCHITECTURE_QUESTION, make_context(agentic_rows)),
        )
        if not decision or decision.strip().upper().startswith("ANSWER"):
            break
        match = re.search(r"SEARCH\\s*:\\s*(.+)", decision, flags=re.IGNORECASE | re.DOTALL)
        if not match or search_number == 2:
            break
        agentic_query = match.group(1).strip()
    agentic_answer = answer_from_evidence("Agentic RAG", agentic_rows)
else:
    print("PoC skipped until Chroma is indexed and both LM Studio models are loaded.")

display(pd.DataFrame(architecture_log))
if architecture_log:
    architecture_summary = (
        pd.DataFrame(architecture_log)
        .groupby("architecture", as_index=False)
        .agg(model_calls=("role", "count"), total_latency_ms=("latency_ms", "sum"))
    )
    display(architecture_summary)"""),
    md("""#### Exercise 4 — Compare the architecture variants

Record, for Basic RAG, HyDE, Corrective RAG, and Agentic RAG: which passages were retrieved; whether the exact date was correctly treated as missing; the final answer's citations; model calls and latency; and one failure or advantage. All variants use one SLM, but its role changes. This is a controlled demonstration, not enough evidence to declare one architecture universally superior. HyDE can retrieve around a generated passage that is itself false; a grader/controller can make a bad decision; and extra calls add latency. The bounded retry/search limit makes these costs visible."""),
    md("""### 10. Test an unanswerable question

RAG should not convert similarity into certainty. Ask something absent from the course corpus. Inspect whether the nearest-neighbor results are merely related or actually answer the question. A robust prompt should state that the evidence is insufficient."""),
    code("""UNANSWERABLE_QUESTION = "What is the campus parking fee?"
unknown_results = retrieve(UNANSWERABLE_QUESTION)
display(pd.DataFrame(unknown_results)) if unknown_results else print("Retrieval skipped: embedding model is not loaded.")
unknown_context = make_context(unknown_results)
unknown_messages = [
    {"role": "system", "content": "Answer only when the retrieved evidence directly supports the answer. Otherwise say the evidence is insufficient. Never infer a fact from similarity alone."},
    {"role": "user", "content": evidence_user_message(UNANSWERABLE_QUESTION, unknown_context)},
]
show_message("system", unknown_messages[0]["content"])
show_message("user", unknown_messages[1]["content"])
unknown_answer = chat(unknown_messages) if unknown_context and chat_ready else None
show_message("assistant", unknown_answer or "[NOT RUN] Requires LM Studio, loaded models, and retrieved context.")"""),
    md("""### 11. Retrieval evaluation and limitations

The package includes a small labelled question set. Its lexical baseline is useful for teaching and testing, but it is not the vector database used above. Compare the semantic results you observed with the expected source labels; then add evaluation questions and calculate hit rate at 1 and 3. Retrieval and answer quality should be reported separately.

Important limitations of this small demo:

- a tiny corpus can make retrieval metrics unstable;
- cosine distance is not answer confidence;
- embeddings and chat models can both be wrong;
- citations generated by a model must be checked by application code;
- one fixed question is not enough to claim a prompt technique is generally superior.

For a stronger evaluation, use the committed gold questions and add paraphrases, ambiguous queries, and unanswerable questions. Keep the test set fixed while comparing configurations."""),
    code("""from lab03_rag.evaluate import evaluate

metrics = evaluate()
display(pd.Series(metrics, name="lexical package baseline"))

print("Vector DB observations should be measured on the same gold questions before drawing a retrieval comparison.")"""),
    md("""### 12. Evaluate semantic retrieval on the fixed question set

Use the same labelled questions for the Chroma index. Hit rate is calculated only for answerable questions; the two unanswerable questions are reported separately because a nearest neighbor always exists, even when it is irrelevant. This is retrieval evaluation, not a confidence-based refusal rule."""),
    code("""GOLD_PATH = LABS_ROOT / "lab03_rag" / "data" / "gold_questions.jsonl"
gold_questions = [json.loads(line) for line in GOLD_PATH.read_text(encoding="utf-8").splitlines() if line]
answerable_questions = [row for row in gold_questions if row["expected_source"] is not None]
unanswerable_questions = [row for row in gold_questions if row["expected_source"] is None]

if embedding_ready and collection.count():
    hits_at_1 = 0
    hits_at_3 = 0
    for row in answerable_questions:
        results = retrieve(row["question"], k=TOP_K)
        sources = [result["source"] for result in results]
        hits_at_1 += bool(sources and sources[0] == row["expected_source"])
        hits_at_3 += row["expected_source"] in sources[:3]
    vector_metrics = {
        "questions": len(answerable_questions),
        "hit_rate_at_1": hits_at_1 / len(answerable_questions),
        "hit_rate_at_3": hits_at_3 / len(answerable_questions),
    }
    display(pd.DataFrame([vector_metrics]))
    unknown_neighbours = []
    for row in unanswerable_questions:
        nearest = retrieve(row["question"], k=1)
        if nearest:
            unknown_neighbours.append({"question": row["question"], "nearest_source": nearest[0]["source"], "cosine_distance": nearest[0]["distance"]})
    display(pd.DataFrame(unknown_neighbours))
else:
    print("Chroma evaluation skipped until embeddings have been indexed.")"""),
    md("""### Lab report checklist

Submit a short `report.md` containing:

1. LM Studio chat and embedding model identifiers, versions/quantizations if visible, and hardware used;
2. Chroma collection name, embedding dimensions, chunk size, overlap, and `top_k`;
3. the retrieved passages for the fixed question and your assessment of whether they support the answer;
4. the visible user/system prompts and assistant outputs for the prompt variants you compare;
5. model-call count and measured latency for each technique;
6. at least one unsupported-answer or citation failure and how you detected it;
7. for each RAG architecture, the retrieved evidence, the assigned SLM roles, whether the missing date stayed unknown, model-call count, and total latency;
8. Chroma hit rate at 1 and 3 on the fixed labelled questions, plus one limitation of the evaluation.

Do not claim that prompting improved the system unless the question, retrieved context, model, and decoding settings were controlled. Do not commit the persistent Chroma database unless your instructor requests it; the source documents and notebook are sufficient to rebuild it.
"""),
]

notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}
NOTEBOOK.write_text(json.dumps(notebook, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Wrote {NOTEBOOK} ({len(cells)} cells)")
