"""CloudSentinel Swarm: Reads real Flask crash logs and performs multi-agent autonomous triage."""

import asyncio
import math
import os
import sys
import time
from typing import List, Tuple

# Ensure CloudSentinel root is in path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from agents.gemini_client import embed_texts_async
from agents.specialists import (
    InfrastructureMetricsSpecialist,
    LogTraceSpecialist,
    SecurityDDoSSpecialist,
    GitDeploymentSpecialist
)
from concurrency.async_orchestrator import AsyncAgentOrchestrator


def read_latest_crash_logs(lines_count: int = 20) -> str:
    log_file = os.path.join(os.path.dirname(__file__), "logs", "app.log")
    if not os.path.exists(log_file):
        return "No log file found. Ensure Flask app was executed."

    with open(log_file, "r", encoding="utf-8") as f:
        all_lines = f.readlines()
        crash_lines = all_lines[-lines_count:]
        return "".join(crash_lines)


def rank_log_lines(
    log_lines: List[str],
    query_embedding: List[float],
    line_embeddings: List[List[float]]
) -> List[Tuple[str, float]]:
    """Rank log lines by cosine similarity to an incident query embedding."""
    if len(log_lines) != len(line_embeddings):
        raise ValueError("Each log line must have a corresponding embedding.")

    query_norm = math.sqrt(sum(value * value for value in query_embedding))
    ranked = []
    for line, embedding in zip(log_lines, line_embeddings):
        if len(embedding) != len(query_embedding):
            raise ValueError("Query and log embeddings must have matching dimensions.")
        line_norm = math.sqrt(sum(value * value for value in embedding))
        similarity = 0.0
        if query_norm and line_norm:
            similarity = sum(
                query_value * line_value
                for query_value, line_value in zip(query_embedding, embedding)
            ) / (query_norm * line_norm)
        ranked.append((line, similarity))
    return sorted(ranked, key=lambda item: item[1], reverse=True)


async def triage_live_crash():
    pipeline_start = time.perf_counter()
    raw_logs = read_latest_crash_logs(15)
    print("=" * 80)
    print("  CLOUDSENTINEL : ANALYZING LIVE APPLICATION CRASH LOGS")
    print("=" * 80)
    print("\n[EXTRACTED REAL LOGS FROM live_demo/logs/app.log]:\n")
    print(raw_logs)
    print("-" * 80)

    log_lines = [line for line in raw_logs.splitlines() if line.strip()]
    ranked_logs: List[Tuple[str, float]] = []
    if log_lines:
        incident_query = (
            "Find log entries relevant to a production Flask payment-checkout API crash "
            "with HTTP 500 errors. Prioritize exceptions, stack traces, timeouts, "
            "resource exhaustion, and database or cache failures."
        )
        print(
            f"-> Sending {len(log_lines)} log lines to Gemini to generate semantic embeddings..."
        )
        embeddings = await embed_texts_async(
            [incident_query] + log_lines,
            task_types=["RETRIEVAL_QUERY"] + ["RETRIEVAL_DOCUMENT"] * len(log_lines)
        )
        ranked_logs = rank_log_lines(log_lines, embeddings[0], embeddings[1:])
        print("-> Highest-similarity log lines selected as triage context:")
        for line, similarity in ranked_logs[:5]:
            print(f"   [{similarity:.3f}] {line}")

    print("-> Launching 4 Gemini Flash Agents simultaneously via asyncio.gather()...\n")

    relevant_log_context = "\n".join(
        f"- {line}" for line, _ in ranked_logs[:5]
    ) or "(No non-empty log lines were available.)"
    task = (
        f"Production Flask microservice 'payment-checkout-api' crashed and threw 500 errors. "
        f"Embedding-ranked relevant log lines (retrieval relevance only, not severity):\n"
        f"{relevant_log_context}\n\n"
        f"Complete log extract:\n{raw_logs}\n"
        f"Investigate the incident, rule out or confirm security attacks, and formulate an immediate remediation."
    )

    specialists = [
        InfrastructureMetricsSpecialist(use_gemini=True),
        LogTraceSpecialist(use_gemini=True),
        SecurityDDoSSpecialist(use_gemini=True),
        GitDeploymentSpecialist(use_gemini=True)
    ]
    orchestrator = AsyncAgentOrchestrator(specialists)

    results, synthesis, elapsed_s = await orchestrator.execute_concurrent(task)

    print("=" * 80)
    print("  INDIVIDUAL SPECIALIST FINDINGS (PARALLEL EXECUTION)")
    print("=" * 80)
    for r in results:
        status_icon = "✓" if r.success else "✗"
        print(f"\n[{status_icon}] {r.role} ({r.agent_name}) - Latency: {r.execution_time_ms/1000:.2f}s:")
        print(f"    {r.analysis}")

    print("\n" + "=" * 80)
    print("  EXECUTIVE POST-MORTEM & ACTION PLAN")
    print("=" * 80)
    print(synthesis["report"])

    print("\n" + "-" * 80)
    total_elapsed_s = time.perf_counter() - pipeline_start
    print(
        f"Embedding and diagnosis completed in {total_elapsed_s:.2f} seconds "
        f"(agent execution: {elapsed_s:.2f}s)."
    )
    print("-" * 80)


if __name__ == "__main__":
    asyncio.run(triage_live_crash())
