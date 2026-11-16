# Instructor note

The source entry point is `Lab04/L4.ipynb`; distribute it as `Labs/Week7-8/L4.ipynb` with the package folders and `pyproject.toml` beside it. The narrative is one fictional project across two conversations, a corrected constraint, and a second fictional team used to test isolation. Keep the conversation's checkpoint, cross-thread fact store, and raw source material visibly distinct.

Run the notebook once before class with the course environment. The core cells run offline. A live LM Studio chat model adds a proposal and an answer comparison; it is not required for the deterministic tests. The student's model proposal is deliberately printed but not saved, making the human/application approval boundary explicit.

The discussion should separate *scope* from *duration*: a thread checkpoint can be durable without becoming long-term, cross-thread memory. Also separate semantic **memory** (remembered facts) from semantic **search** (a retrieval technique). Explain that a wiki page is a derived synthesis, while the original conversations remain the source of truth.

The reference `FactStore` keeps revision history after `forget`; the assessed extension asks students to implement full erasure and test it. The bounded history window in Section 3 deliberately drops the early 8 GB constraint. Students must either preserve it in a summary or retrieve it selectively. Judge the result on the fixed long-thread example, not on the elegance of the summary prose.

The Markdown wiki makes links and maintenance tangible without a graph database. Ask students what happens when a source contradicts an existing page, a link points nowhere, or a derived page loses provenance. A temporal graph-memory framework may be mentioned as a scaling option, but a product comparison is not the lab's assessed work.
