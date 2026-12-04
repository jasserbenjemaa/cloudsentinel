"""Asynchronous Multi-Agent Orchestrator using asyncio."""

from __future__ import annotations
import asyncio
import time
from typing import List, Tuple, Dict, Any, Optional
from agents.base import BaseAgent, SpecialistResult
from agents.aggregator import SynthesisAggregator


class AsyncAgentOrchestrator:
    """Orchestrates parallel execution of specialist agents using asyncio fan-out/fan-in."""

    def __init__(self, specialists: List[BaseAgent], aggregator: Optional[SynthesisAggregator] = None):
        self.specialists = specialists
        self.aggregator = aggregator or SynthesisAggregator()

    async def execute_concurrent(
        self,
        task: str,
        timeout_seconds: Optional[float] = None
    ) -> Tuple[List[SpecialistResult], Dict[str, Any], float]:
        """Runs all specialists concurrently using asyncio.gather with error boundary.
        Returns: (results_list, aggregated_report, total_wall_clock_time_s)"""
        start = time.perf_counter()

        async def _run_with_timeout(agent: BaseAgent) -> SpecialistResult:
            try:
                coro = agent.process(task)
                if timeout_seconds:
                    return await asyncio.wait_for(coro, timeout=timeout_seconds)
                return await coro
            except asyncio.TimeoutError:
                return SpecialistResult(
                    agent_name=agent.name,
                    role=agent.role,
                    analysis="",
                    confidence=0.0,
                    execution_time_ms=(time.perf_counter() - start) * 1000,
                    success=False,
                    error_message=f"Agent exceeded timeout limit of {timeout_seconds}s"
                )
            except Exception as e:
                return SpecialistResult(
                    agent_name=agent.name,
                    role=agent.role,
                    analysis="",
                    confidence=0.0,
                    execution_time_ms=(time.perf_counter() - start) * 1000,
                    success=False,
                    error_message=f"Execution error: {type(e).__name__} - {e}"
                )

        # Fan-out: execute all specialists concurrently
        raw_results = await asyncio.gather(
            *[_run_with_timeout(agent) for agent in self.specialists],
            return_exceptions=True
        )

        results: List[SpecialistResult] = []
        for agent, res in zip(self.specialists, raw_results):
            if isinstance(res, SpecialistResult):
                results.append(res)
            elif isinstance(res, Exception):
                results.append(SpecialistResult(
                    agent_name=agent.name,
                    role=agent.role,
                    analysis="",
                    confidence=0.0,
                    execution_time_ms=(time.perf_counter() - start) * 1000,
                    success=False,
                    error_message=f"Unhandled exception: {res}"
                ))

        # Fan-in: aggregate results
        synthesis = self.aggregator.aggregate(task, results)
        wall_clock_s = time.perf_counter() - start
        return results, synthesis, wall_clock_s

    async def execute_sequential(self, task: str) -> Tuple[List[SpecialistResult], Dict[str, Any], float]:
        """Runs specialists strictly one after another (baseline for benchmarking)."""
        start = time.perf_counter()
        results: List[SpecialistResult] = []

        for agent in self.specialists:
            res = await agent.process(task)
            results.append(res)

        synthesis = self.aggregator.aggregate(task, results)
        wall_clock_s = time.perf_counter() - start
        return results, synthesis, wall_clock_s
