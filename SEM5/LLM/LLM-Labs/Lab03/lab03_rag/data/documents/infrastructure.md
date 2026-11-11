# Laboratory infrastructure

Python 3.12 is the reference environment. The default exercises use a deterministic test double, so a GPU and an API key are not required. A live model can be reached through an OpenAI-compatible endpoint.

Tests must not depend on a live external service. Model outputs and retrieved documents are untrusted inputs and require validation. State-changing tools require explicit approval and must be idempotent.

