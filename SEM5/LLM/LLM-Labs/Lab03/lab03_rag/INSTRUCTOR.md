# Instructor note

The entrypoint is `Lab03/L3.ipynb`. The guided flow is document inspection → chunking → LM Studio embeddings → persistent Chroma indexing → retrieval inspection and evaluation → prompt comparisons → architecture comparisons.

The corpus deliberately contains `syllabus-copy.md` as an exact duplicate. Students should observe four loaded files but only three unique documents. Its size is intentionally small so each source can be inspected in the notebook; discuss why real corpora need more varied evaluation data.

The lexical package implementation is retained as a deterministic test baseline. The notebook's Chroma index is the hands-on semantic retriever. Its vector database is generated locally and should not be committed by default.

The prompt comparison is a concrete advising use case: prepare a student for project milestone 3 by synthesizing milestone, submission/assessment, and technical practices, while explicitly identifying the missing deadline. Keep the question, retrieved context, and four-row output contract fixed. The five runnable techniques are zero-shot instruction (baseline), few-shot prompting, RAG context with explicit evidence instructions, self-prompting/question decomposition, and self-reflection/critique-and-revise. The notebook prints a separator, each message, and the model response. Self-reflection's second call and total latency are visible. Students score coverage, citations, missing-information handling, and unsupported claims so the comparison is meaningful even when two answers sound similar.

The advanced course techniques (role prompting, chain-of-thought cues, meta-prompting, Auto-CoT, self-consistency, and tree-of-thoughts) remain lecture discussion rather than Lab 3 runs. Do not ask students to expose private chain-of-thought. Treat generated citations as claims to validate, not proof that retrieval was correct.

The architecture section compares the basic retrieve-then-answer pipeline with HyDE, corrective RAG (one retry maximum), and agentic RAG (two read-only searches maximum). All use the same configured LM Studio chat SLM; system instructions assign distinct roles. A missing milestone date is used to make unsupported inference observable. Emphasize that HyDE's generated hypothetical passage is only a retrieval query, never evidence. Grading and controller decisions are themselves fallible, and extra calls increase latency. The diagrams are rendered as notebook HTML so they do not depend on a Mermaid or network renderer.

Before class, verify LM Studio can serve both the configured embedding model and a chat SLM from `http://localhost:1234/v1`. Students can list visible IDs at `/v1/models`. If a different embedding model is used, create a new Chroma collection name; never mix vectors from different embedding models in one collection.
