"""Comprehensive unit test suite for CloudSentinel."""

import unittest
import asyncio

from agents.base import AgentMessage, SpecialistResult
from agents.specialists import (
    InfrastructureMetricsSpecialist,
    LogTraceSpecialist,
    SecurityDDoSSpecialist,
    GitDeploymentSpecialist,
    CloudIncidentSpecialist
)
from concurrency.async_orchestrator import AsyncAgentOrchestrator
from concurrency.thread_workers import ConcurrentToolExecutor
from concurrency.process_workers import ParallelProcessor
from concurrency.message_broker import AsyncMessageBroker


class TestCloudSentinelSystem(unittest.IsolatedAsyncioTestCase):
    """Async and parallel unit test cases for CloudSentinel."""

    async def test_async_agent_orchestration_concurrency(self):
        """Verifies incident telemetry agents execute concurrently and wall-clock time is sub-additive."""
        specialists = [
            InfrastructureMetricsSpecialist(use_gemini=False),
            LogTraceSpecialist(use_gemini=False),
            SecurityDDoSSpecialist(use_gemini=False),
            GitDeploymentSpecialist(use_gemini=False)
        ]
        orchestrator = AsyncAgentOrchestrator(specialists)
        alert = "ALERT [Sev-1]: 504 Gateway Timeout on microservice-payments | Pod OOMKilled"

        results, synthesis, elapsed_s = await orchestrator.execute_concurrent(alert)

        self.assertEqual(len(results), 4)
        self.assertTrue(all(r.success for r in results))
        self.assertEqual(synthesis["successful_count"], 4)
        self.assertEqual(synthesis["failed_count"], 0)
        self.assertIn("Multi-Agent Executive Synthesis", synthesis["report"])

        # 4 agents with 0.2s latency each -> concurrent time must be < 0.50s
        self.assertLess(elapsed_s, 0.50, f"Expected concurrent execution < 0.50s, got {elapsed_s:.3f}s")

    async def test_partial_failure_and_timeout_resilience(self):
        """Verifies that a slow telemetry source does not block other agents."""
        fast_agent = CloudIncidentSpecialist("FastInfra", "Infra Role", "Prompt", simulated_latency_s=0.05, use_gemini=False)
        slow_agent = CloudIncidentSpecialist("SlowLogSource", "Log Role", "Prompt", simulated_latency_s=0.6, use_gemini=False)

        orchestrator = AsyncAgentOrchestrator([fast_agent, slow_agent])
        results, synthesis, elapsed_s = await orchestrator.execute_concurrent(
            "Quick alert", timeout_seconds=0.20
        )

        self.assertEqual(len(results), 2)
        self.assertTrue(results[0].success)
        self.assertFalse(results[1].success)
        self.assertIn("timeout", results[1].error_message.lower())
        self.assertEqual(synthesis["successful_count"], 1)
        self.assertEqual(synthesis["failed_count"], 1)
        self.assertTrue(len(synthesis["missing_perspectives"]) > 0)

    def test_multithreaded_tool_executor(self):
        """Verifies ThreadPoolExecutor concurrent telemetry retrieval."""
        executor = ConcurrentToolExecutor(max_workers=4)
        queries = [
            ("Prometheus", "query A"),
            ("Loki", "query B"),
            ("GitHub", "query C"),
            ("WAF", "query D")
        ]
        results, elapsed_s = executor.execute_tools_threaded(queries)
        self.assertEqual(len(results), 4)
        self.assertTrue(all(r["status"] == "healthy" for r in results))
        self.assertLess(elapsed_s, 0.45)

    def test_multiprocessing_embedding_compute(self):
        """Verifies ProcessPoolExecutor true CPU parallel computing for log analysis."""
        processor = ParallelProcessor(max_workers=2)
        chunks = ["Log line 1", "Log line 2"]
        results, elapsed_s = processor.process_chunks_parallel(chunks)
        self.assertEqual(len(results), 2)
        for r in results:
            self.assertIn("chunk_id", r)
            self.assertIn("normalized_norm", r)
            self.assertAlmostEqual(r["normalized_norm"], 1.0, delta=1e-4)

    async def test_message_broker_pubsub_and_dlq(self):
        """Verifies publish-subscribe, consumer retry, and Dead Letter Queue."""
        broker = AsyncMessageBroker(max_retries=2)
        queue = broker.subscribe("cluster.alerts")

        valid_msg = AgentMessage("K8s", "Sentinel", "Normal alert payload", topic="cluster.alerts")
        await broker.publish("cluster.alerts", valid_msg)

        received = []
        async def mock_handler(msg: AgentMessage):
            received.append(msg.content)

        await broker.process_with_retry(queue, mock_handler)
        self.assertEqual(received, ["Normal alert payload"])

        poison_msg = AgentMessage("K8s", "Sentinel", "Corrupt payload", topic="cluster.alerts")
        await broker.publish("cluster.alerts", poison_msg)

        async def faulty_handler(msg: AgentMessage):
            raise ValueError("Corrupt frame")

        for _ in range(3):
            await broker.process_with_retry(queue, faulty_handler)

        self.assertFalse(broker.dead_letter_queue.empty())
        dead_msg = await broker.dead_letter_queue.get()
        self.assertEqual(dead_msg.content, "Corrupt payload")
        self.assertIn("dlq_reason", dead_msg.metadata)

    async def test_live_gemini_flash_concurrent_call(self):
        """Verifies real Gemini Flash API concurrent calls using provided key."""
        specialists = [
            InfrastructureMetricsSpecialist(use_gemini=True),
            SecurityDDoSSpecialist(use_gemini=True)
        ]
        orchestrator = AsyncAgentOrchestrator(specialists)
        alert = "Test alert: Redis connection pool exhaustion"
        results, synthesis, elapsed_s = await orchestrator.execute_concurrent(alert)
        self.assertEqual(len(results), 2)
        self.assertTrue(all(r.success for r in results))
        self.assertTrue(all(len(r.analysis) > 10 for r in results))


if __name__ == "__main__":
    unittest.main()
