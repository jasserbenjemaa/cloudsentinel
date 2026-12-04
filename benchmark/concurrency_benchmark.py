"""CloudSentinel empirical benchmark."""

import asyncio
import os
from typing import Dict, Any
from agents.specialists import (
    InfrastructureMetricsSpecialist,
    LogTraceSpecialist,
    SecurityDDoSSpecialist,
    GitDeploymentSpecialist
)
from concurrency.async_orchestrator import AsyncAgentOrchestrator
from concurrency.thread_workers import ConcurrentToolExecutor
from concurrency.process_workers import ParallelProcessor


def run_full_benchmark() -> Dict[str, Any]:
    print("=" * 75)
    print("  CLOUDSENTINEL EMPIRICAL CONCURRENCY & PARALLEL SPEEDUP BENCHMARKS")
    print(f"  CPU Cores Detected: {os.cpu_count()}")
    print("=" * 75)

    results = {}

    # 1. Asynchronous SRE Agent Fan-Out
    print("\n[1/3] Benchmarking Multi-Agent Incident Triage (asyncio vs Sequential)...")
    specialists = [
        InfrastructureMetricsSpecialist("Agent_Infra"),
        LogTraceSpecialist("Agent_LogTrace"),
        SecurityDDoSSpecialist("Agent_Security"),
        GitDeploymentSpecialist("Agent_GitRelease")
    ]
    orchestrator = AsyncAgentOrchestrator(specialists)
    alert = "ALERT [Sev-1]: 504 Gateway Timeout on microservice-payments | Pod OOMKilled"

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    _, _, t_seq_agents = loop.run_until_complete(orchestrator.execute_sequential(alert))
    _, synthesis, t_async_agents = loop.run_until_complete(orchestrator.execute_concurrent(alert))
    loop.close()

    speedup_async = t_seq_agents / max(t_async_agents, 0.0001)
    results["agents"] = {
        "sequential_s": t_seq_agents,
        "concurrent_s": t_async_agents,
        "speedup": speedup_async,
        "efficiency": speedup_async / len(specialists),
        "agents_count": len(specialists)
    }
    print(f"  -> Sequential: {t_seq_agents:.4f}s | Concurrent: {t_async_agents:.4f}s | Speedup: {speedup_async:.2f}x")

    # 2. Multi-threaded Telemetry Tool Execution
    print("\n[2/3] Benchmarking Telemetry Fetching (ThreadPoolExecutor vs Sequential)...")
    telemetry_requests = [
        ("PrometheusAPI", "/api/v1/query?query=container_memory_usage_bytes"),
        ("LokiLogStream", "/loki/api/v1/query_range?query={app='payments'}"),
        ("GitHubReleaseAPI", "/repos/company/payments/commits/HEAD"),
        ("CloudflareWAF", "/client/v4/zones/zone_id/security/events")
    ]
    tool_executor = ConcurrentToolExecutor(max_workers=4)
    _, t_seq_tools = tool_executor.execute_tools_sequential(telemetry_requests)
    _, t_thread_tools = tool_executor.execute_tools_threaded(telemetry_requests)

    speedup_threads = t_seq_tools / max(t_thread_tools, 0.0001)
    results["tools"] = {
        "sequential_s": t_seq_tools,
        "concurrent_s": t_thread_tools,
        "speedup": speedup_threads,
        "efficiency": speedup_threads / 4,
        "tasks_count": len(telemetry_requests)
    }
    print(f"  -> Sequential: {t_seq_tools:.4f}s | Concurrent: {t_thread_tools:.4f}s | Speedup: {speedup_threads:.2f}x")

    # 3. Multiprocessing Log Clustering
    print("\n[3/3] Benchmarking CPU Log Clustering (multiprocessing vs Sequential)...")
    chunks = [
        f"Kubernetes cluster node {i} diagnostic logs: OOMKilled redis connection timeout"
        for i in range(4)
    ]
    proc_processor = ParallelProcessor(max_workers=min(4, os.cpu_count() or 4))
    _, t_seq_proc = proc_processor.process_chunks_sequential(chunks)
    _, t_par_proc = proc_processor.process_chunks_parallel(chunks)

    speedup_proc = t_seq_proc / max(t_par_proc, 0.0001)
    results["multiprocessing"] = {
        "sequential_s": t_seq_proc,
        "concurrent_s": t_par_proc,
        "speedup": speedup_proc,
        "efficiency": speedup_proc / proc_processor.max_workers,
        "workers_count": proc_processor.max_workers
    }
    print(f"  -> Sequential: {t_seq_proc:.4f}s | Parallel: {t_par_proc:.4f}s | Speedup: {speedup_proc:.2f}x")

    print("\n" + "=" * 75)
    print("  CLOUDSENTINEL BENCHMARK SUMMARY & PERFORMANCE SPEEDUP METRICS")
    print("=" * 75)
    print(f"{'Subsystem':<26} | {'Sequential':<12} | {'Concurrent':<12} | {'Speedup':<8} | {'Efficiency'}")
    print("-" * 75)
    print(f"{'Multi-Agent (asyncio)':<26} | {t_seq_agents:8.4f}s    | {t_async_agents:8.4f}s    | {speedup_async:6.2f}x  | {speedup_async/len(specialists):.1%}")
    print(f"{'Telemetry (threads)':<26} | {t_seq_tools:8.4f}s    | {t_thread_tools:8.4f}s    | {speedup_threads:6.2f}x  | {speedup_threads/4:.1%}")
    print(f"{'Log Vectors (processes)':<26} | {t_seq_proc:8.4f}s    | {t_par_proc:8.4f}s    | {speedup_proc:6.2f}x  | {speedup_proc/proc_processor.max_workers:.1%}")
    print("=" * 75)

    return results


if __name__ == "__main__":
    run_full_benchmark()
