"""CloudSentinel: Main CLI entry point."""

import asyncio
import sys
import os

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
from concurrency.thread_workers import ConcurrentToolExecutor
from concurrency.process_workers import ParallelProcessor
from concurrency.message_broker import AsyncMessageBroker
from agents.base import AgentMessage
from benchmark.concurrency_benchmark import run_full_benchmark
from tests.run_tests import run_tests


async def demo_async_multi_agent():
    print("\n--- 1. Asynchronous Multi-Agent Incident Triage (CloudSentinel) ---")
    specialists = [
        InfrastructureMetricsSpecialist(),
        LogTraceSpecialist(),
        SecurityDDoSSpecialist(),
        GitDeploymentSpecialist()
    ]
    orchestrator = AsyncAgentOrchestrator(specialists)
    alert = "ALERT [Sev-1]: 504 Gateway Timeout on microservice-payments | Pod OOMKilled"
    print(f"Triggered Alert: {alert}")
    print(f"Dispatching to {len(specialists)} telemetry specialists in parallel via asyncio.gather()...\n")

    results, synthesis, elapsed_s = await orchestrator.execute_concurrent(alert)
    print(synthesis["report"])
    print(f"\nTotal Triage Response Time: {elapsed_s:.3f}s (All specialists evaluated in parallel)")


def demo_multiprocessing():
    print("\n--- 2. High-Performance Multiprocessing Log Clustering (Bypassing GIL) ---")
    log_chunks = [
        "Kubernetes kernel log buffer: Out of memory kill process 8912 (redis-client) score 851",
        "Istio service mesh access log: HTTP 504 upstream timeout upstream_cluster=payments-backend",
        "WAF edge telemetry: incoming 1,420 req/s normal distribution IP country=TN protocol=HTTP/2",
        "Git release commit diff: pool.setMaxTotal(100) without socket keepalive timeout release=v2.4.1"
    ]
    processor = ParallelProcessor(max_workers=4)
    print(f"Tokenizing and embedding {len(log_chunks)} log clusters across 4 CPU OS processes...")
    results, elapsed_s = processor.process_chunks_parallel(log_chunks)
    for r in results:
        print(f"  Log Cluster {r['chunk_id']}: Normalized Norm = {r['norm']:.4f}, First 5 dims = {[round(x, 3) for x in r['first_5_dims']]}")
    print(f"Total Multiprocessing Compute Time: {elapsed_s:.3f}s")


def demo_threaded_tools():
    print("\n--- 3. Concurrent Multi-Threaded SRE Telemetry Fetching ---")
    telemetry_sources = [
        ("PrometheusAPI", "GET /api/v1/query?query=container_memory_usage_bytes"),
        ("LokiLogStream", "GET /loki/api/v1/query_range?query={app='payments'}"),
        ("GitHubReleaseAPI", "GET /repos/company/payments/commits/HEAD"),
        ("CloudflareWAF", "GET /client/v4/zones/zone_id/security/events")
    ]
    executor = ConcurrentToolExecutor(max_workers=4)
    print(f"Fetching {len(telemetry_sources)} telemetry feeds concurrently using ThreadPoolExecutor...")
    results, elapsed_s = executor.execute_tools_threaded(telemetry_sources)
    for r in results:
        print(f"  [{r['tool']}] -> {r['payload']} (Latency: {r['latency_ms']:.1f}ms)")
    print(f"Total Threaded Wall-Clock Time: {elapsed_s:.3f}s")


async def demo_message_broker():
    print("\n--- 4. Asynchronous Message Broker & Dead Letter Queue (DLQ) ---")
    broker = AsyncMessageBroker(max_retries=2)
    queue = broker.subscribe("cluster.alerts")

    # Message 1: Normal alert
    msg1 = AgentMessage("K8s_Monitor", "TriageSwarm", "Pod healthy after restart", topic="cluster.alerts")
    await broker.publish("cluster.alerts", msg1)

    async def normal_handler(msg: AgentMessage):
        print(f"  [Broker Consumer] Successfully processed alert {msg.message_id}: '{msg.content}'")

    await broker.process_with_retry(queue, normal_handler)

    # Message 2: Poison alert
    poison = AgentMessage("K8s_Monitor", "TriageSwarm", "Corrupted frame packet", topic="cluster.alerts")
    await broker.publish("cluster.alerts", poison)

    async def failing_handler(msg: AgentMessage):
        print(f"  [Broker Consumer] Transient parse error on attempt {msg.retry_count + 1}...")
        raise RuntimeError("Invalid JSON payload schema")

    for _ in range(3):
        await broker.process_with_retry(queue, failing_handler)

    if not broker.dead_letter_queue.empty():
        dead_msg = await broker.dead_letter_queue.get()
        print(f"  [DLQ Quarantined] Alert {dead_msg.message_id} routed to Dead Letter Queue: {dead_msg.metadata['dlq_reason']}")


def main():
    print("=" * 80)
    print("  CloudSentinel : Système Multi-Agents Concurrent et Distribué")
    print("  Module : Systèmes Parallèles et Distribués (ISAMM - Dr. Ebdelli Mounira)")
    print("=" * 80)

    if len(sys.argv) > 1:
        choice = sys.argv[1]
    else:
        choice = "all"

    if choice in ("1", "agent"):
        asyncio.run(demo_async_multi_agent())
    elif choice in ("2", "process"):
        demo_multiprocessing()
    elif choice in ("3", "thread"):
        demo_threaded_tools()
    elif choice in ("4", "broker"):
        asyncio.run(demo_message_broker())
    elif choice in ("5", "bench", "benchmark"):
        run_full_benchmark()
    elif choice in ("6", "test", "tests"):
        run_tests()
    else:
        asyncio.run(demo_async_multi_agent())
        demo_multiprocessing()
        demo_threaded_tools()
        asyncio.run(demo_message_broker())
        run_full_benchmark()
        run_tests()


if __name__ == "__main__":
    main()
