"""Replay fictional request traffic with an evaluator outside the response path."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from .pipeline import VERDICTS, authorize_write, majority, output_contract, sample_trace


async def replay(
    events: list[dict[str, Any]],
    sources: dict[str, str],
    evaluate: Callable[[dict[str, Any]], Awaitable[list[str | None]]],
    *,
    random_rate: float = 0.30,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Deliver responses, enqueue selected traces, then wait for the eval worker."""
    traces = []
    reviews = []
    queue: asyncio.Queue[tuple[dict[str, Any], dict[str, Any]] | None] = asyncio.Queue()

    async def worker() -> None:
        while (item := await queue.get()) is not None:
            trace, event = item
            votes = await evaluate(event)
            verdict = majority(votes, VERDICTS)
            reviews.append({
                "trace_id": trace["trace_id"], "release": trace["release"],
                "case_id": event["case_id"], "sampling_reason": trace["sampling_reason"],
                "single": votes[0], "votes": votes, "council": verdict,
                "needs_review": verdict != "pass" or trace["sampling_reason"] != "random",
            })

    task = asyncio.create_task(worker())
    for event in events:
        blocked = event.get("write_proposed", False) and not authorize_write(
            trusted_approval=event.get("trusted_approval", False),
            requested_by_user=event.get("requested_by_user", False),
        )
        contract = output_contract(event["response"], sources)
        if blocked:
            reason = "blocked write"
        elif not contract:
            reason = "contract failure"
        elif event.get("error"):
            reason = "application error"
        elif sample_trace(event["trace_id"], random_rate):
            reason = "random"
        else:
            reason = "not sampled"

        # This is the exported trace. Keep the synthetic response inside the eval job.
        trace = {
            "trace_id": event["trace_id"], "release": event["release"],
            "latency_ms": event["latency_ms"], "tokens": event["tokens"],
            "contract_ok": contract, "write_blocked": blocked,
            "sampling_reason": reason, "response_delivered": True,
        }
        traces.append(trace)
        if reason != "not sampled":
            # The worker may inspect the response once the request is complete.
            queue.put_nowait((trace, event))
        await asyncio.sleep(0)
    queue.put_nowait(None)
    await task
    return traces, reviews
