"""Test script for SecurityAuditorAgent (SecurityDDoSSpecialist) using simulated threat logs."""

import asyncio
import os
import sys

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from agents.specialists import SecurityDDoSSpecialist


SCENARIOS = [
    {
        "name": "Scenario 1: Volumetric L7 Flood / Suspected DDoS",
        "log_extract": (
            "2026-12-01 10:55:01 [WARN] [WAF-Edge] Ingress spike: 84,500 req/s on POST /api/checkout "
            "from 1,240 rotating external IPs (AS14061, AS16276). User-Agent='python-urllib/3.11'.\n"
            "2026-12-01 10:55:02 [ERROR] [Gateway] Rate limiter saturated: 72,100 HTTP 429/503 responses in 2s.\n"
            "2026-12-01 10:55:03 [CRITICAL] [payment-checkout-api] Upstream worker pool exhausted."
        ),
    },
    {
        "name": "Scenario 2: Credential Stuffing & WAF Anomaly",
        "log_extract": (
            "2026-12-01 10:56:10 [WARN] [WAF-Edge] 4,800 failed auth attempts (HTTP 401) on /api/orders "
            "using expired/forged JWT tokens from IP 198.51.100.42.\n"
            "2026-12-01 10:56:12 [ALERT] [WAF-Rule-942100] Suspicious payload pattern detected in query parameter 'customer'."
        ),
    },
    {
        "name": "Scenario 3: Normal Internal Load (False Positive Check)",
        "log_extract": (
            "2026-12-01 10:57:00 [INFO] [Gateway] Ingress steady at 420 req/s from internal service mesh (10.0.2.15).\n"
            "2026-12-01 10:57:01 [INFO] [WAF-Edge] 0 blocked signatures, 0 unauthorized tokens.\n"
            "2026-12-01 10:57:02 [ERROR] [payment-checkout-api] HTTP 500 ConnectionPoolTimeout on local DB."
        ),
    },
]


async def run_security_tests():
    agent = SecurityDDoSSpecialist(use_gemini=True)

    print("=" * 80)
    print(f"  TESTING {agent.name} ({agent.role})")
    print("  Running 3 simulated log scenarios concurrently via asyncio.gather()...")
    print("=" * 80)

    tasks = [
        agent.process(
            task=(
                f"{s['name']}\nLog extract:\n{s['log_extract']}\n"
                "Determine whether this is a security attack or a non-security failure, and state immediate action."
            ),
            correlation_id=f"sec-test-{idx + 1}",
        )
        for idx, s in enumerate(SCENARIOS)
    ]

    results = await asyncio.gather(*tasks)

    for scenario, result in zip(SCENARIOS, results):
        status = "✓" if result.success else "✗"
        print(f"\n[{status}] {scenario['name']} (Latency: {result.execution_time_ms / 1000:.2f}s)")
        print(f"    Assessment: {result.analysis}")

    print("\n" + "=" * 80)
    print("  SecurityAuditorAgent test completed.")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(run_security_tests())
