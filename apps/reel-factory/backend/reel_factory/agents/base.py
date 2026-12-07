"""Base agent runner persisting telemetry, prompts, outputs, and errors."""
from __future__ import annotations

import time
from typing import Any, Callable

from sqlalchemy.orm import Session

from ..models import AgentExecution


def execute_agent(
    db: Session,
    *,
    agent_name: str,
    run_id: str | None = None,
    idea_id: str | None = None,
    provider: str = "local",
    model: str = "deterministic-editorial-v1",
    prompt_version: str = "v1",
    inputs: dict[str, Any],
    fn: Callable[[dict[str, Any]], dict[str, Any]],
) -> dict[str, Any]:
    started = time.perf_counter()
    error_text: str | None = None
    output: dict[str, Any] = {}
    try:
        output = fn(inputs)
        return output
    except Exception as exc:
        error_text = str(exc)
        raise
    finally:
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        rec = AgentExecution(
            run_id=run_id,
            idea_id=idea_id,
            agent_name=agent_name,
            provider=provider,
            model=model,
            prompt_version=prompt_version,
            input_json=inputs,
            output_json=output,
            cost_usd=0.0,
            latency_ms=elapsed_ms,
            error=error_text,
        )
        db.add(rec)
        db.flush()
