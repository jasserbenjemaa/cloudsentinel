"""Stress / Load Generator: Floods the local Flask payment microservice to trigger a crash."""

import urllib.request
import urllib.error
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

TARGET_URL = "http://127.0.0.1:5000/api/checkout"
CONCURRENT_REQUESTS = 60


def send_request(request_id: int):
    t0 = time.perf_counter()
    try:
        req = urllib.request.Request(
            TARGET_URL,
            data=b'{"amount": 99.95, "currency": "USD"}',
            headers={"Content-Type": "application/json", "User-Agent": "LoadTester/2.0"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            elapsed = time.perf_counter() - t0
            return (request_id, resp.status, elapsed, "OK")
    except urllib.error.HTTPError as e:
        elapsed = time.perf_counter() - t0
        return (request_id, e.code, elapsed, f"CRASH: {e.reason}")
    except Exception as e:
        elapsed = time.perf_counter() - t0
        return (request_id, 0, elapsed, f"CONNECTION_FAIL: {str(e)}")


def run_attack():
    print("=" * 70)
    print("  SIMULATING HIGH-CONCURRENCY SURGE ON FLASK PAYMENT API")
    print(f"  Target: {TARGET_URL}")
    print(f"  Sending {CONCURRENT_REQUESTS} parallel requests via ThreadPoolExecutor...")
    print("=" * 70)

    t_start = time.perf_counter()
    results = []

    with ThreadPoolExecutor(max_workers=30) as executor:
        futures = [executor.submit(send_request, i) for i in range(CONCURRENT_REQUESTS)]
        for f in as_completed(futures):
            results.append(f.result())

    total_time = time.perf_counter() - t_start

    success_count = sum(1 for r in results if r[1] == 200)
    error_500_count = sum(1 for r in results if r[1] == 500)
    conn_fail_count = sum(1 for r in results if r[1] == 0)

    print("\n--- RESULTS OF STRESS LOAD ---")
    print(f"Total Requests: {CONCURRENT_REQUESTS} in {total_time:.2f}s")
    print(f"✓ 200 OK (Handled): {success_count}")
    print(f"✗ 500 Internal Server Errors (Crashed): {error_500_count}")
    print(f"✗ Failed Connections (Service Dropped): {conn_fail_count}")

    if error_500_count > 0 or conn_fail_count > 0:
        print("\n💥 SERVICE IS DOWN! Errors recorded in live_demo/logs/app.log")
    else:
        print("\nService survived the load.")


if __name__ == "__main__":
    run_attack()
