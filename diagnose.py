"""Interactive Problem Solver: Run CloudSentinel agents on any custom incident or problem."""

import asyncio
import sys
import os
import time

root_dir = os.path.abspath(os.path.dirname(__file__))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from agents.specialists import (
    InfrastructureMetricsSpecialist,
    LogTraceSpecialist,
    SecurityDDoSSpecialist,
    GitDeploymentSpecialist
)
from concurrency.async_orchestrator import AsyncAgentOrchestrator
from agents.aggregator import SynthesisAggregator


async def solve_incident(problem_description: str):
    print("\n" + "=" * 80)
    print("  CLOUDSENTINEL : CONCURRENT MULTI-AGENT INCIDENT INVESTIGATION")
    print("=" * 80)
    print(f"\n[Problem Statement]:\n{problem_description}\n")
    print("-> Dispatching task in parallel across 4 Gemini Flash specialists via asyncio.gather()...\n")

    specialists = [
        InfrastructureMetricsSpecialist(use_gemini=True),
        LogTraceSpecialist(use_gemini=True),
        SecurityDDoSSpecialist(use_gemini=True),
        GitDeploymentSpecialist(use_gemini=True)
    ]
    orchestrator = AsyncAgentOrchestrator(specialists)

    t0 = time.perf_counter()
    results, synthesis, elapsed_s = await orchestrator.execute_concurrent(problem_description)
    
    print("-" * 80)
    print("  PARALLEL AGENT FINDINGS (EVALUATED CONCURRENTLY)")
    print("-" * 80)

    for r in results:
        status_icon = "✓" if r.success else "✗"
        print(f"\n[{status_icon}] {r.role} ({r.agent_name}) - Took {r.execution_time_ms/1000:.2f}s:")
        print(f"    {r.analysis}")

    print("\n" + "=" * 80)
    print("  MASTER AGGREGATOR : FINAL ROOT CAUSE & ROLLBACK ACTION PLAN")
    print("=" * 80)
    print(synthesis["report"])

    print("\n" + "-" * 80)
    print(f"Total Parallel Wall-Clock Time: {elapsed_s:.2f} seconds.")
    print("All 4 specialists conducted their domain audit simultaneously.")
    print("-" * 80)


def main():
    if len(sys.argv) > 1:
        problem = " ".join(sys.argv[1:])
    else:
        print("\nEnter the incident, error alert, or problem to investigate:")
        print("(Press Enter to use default Sev-1 scenario)\n")
        user_input = input("> ").strip()
        if user_input:
            problem = user_input
        else:
            problem = (
                "Microservice 'auth-service' latency spiked from 25ms to 4,200ms. "
                "Database connection pool reached 100% capacity with 85 waiting threads. "
                "Node worker-4 CPU load is at 99%. Ingress returning 502 Bad Gateway to 35% of login requests. "
                "Commit 'refactor: add user session caching with redis fallback' was deployed 25 minutes ago."
            )

    asyncio.run(solve_incident(problem))


if __name__ == "__main__":
    main()
