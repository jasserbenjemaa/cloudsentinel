"""Multi-threaded concurrent telemetry tool execution using ThreadPoolExecutor."""

import time
from typing import List, Dict, Any, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed


def _simulated_telemetry_fetch(tool_name: str, endpoint: str, latency: float = 0.15) -> Dict[str, Any]:
    """Simulates real-world SRE telemetry network calls (Prometheus, Loki, GitHub, WAF)."""
    start = time.perf_counter()
    time.sleep(latency)
    return {
        "tool": tool_name,
        "endpoint": endpoint,
        "status": "healthy",
        "latency_ms": (time.perf_counter() - start) * 1000,
        "payload": f"Telemetry metrics retrieved from {tool_name} [{endpoint}]"
    }


class ConcurrentToolExecutor:
    """Executes external SRE telemetry tool queries in parallel using worker thread pools."""

    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers

    def execute_tools_threaded(self, tool_requests: List[Tuple[str, str]]) -> Tuple[List[Dict[str, Any]], float]:
        """Execute multiple telemetry queries in parallel across worker threads."""
        start = time.perf_counter()
        results: List[Dict[str, Any]] = []

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_req = {
                executor.submit(_simulated_telemetry_fetch, tool, ep): (tool, ep)
                for tool, ep in tool_requests
            }
            for future in as_completed(future_to_req):
                results.append(future.result())

        elapsed_s = time.perf_counter() - start
        return results, elapsed_s

    def execute_tools_sequential(self, tool_requests: List[Tuple[str, str]]) -> Tuple[List[Dict[str, Any]], float]:
        """Execute multiple telemetry queries sequentially."""
        start = time.perf_counter()
        results = [_simulated_telemetry_fetch(tool, ep) for tool, ep in tool_requests]
        elapsed_s = time.perf_counter() - start
        return results, elapsed_s
