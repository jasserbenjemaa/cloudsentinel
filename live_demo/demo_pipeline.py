"""CloudSentinel: Automated End-to-End Live Demo Pipeline.
1. Starts target Flask microservice
2. Floods it with concurrent requests to cause real 500 errors
3. Triggers CloudSentinel agents to analyze the live crash
"""

import subprocess
import sys
import time
import os
import urllib.request

demo_dir = os.path.abspath(os.path.dirname(__file__))


def wait_for_server(url: str, timeout: float = 5.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.3)
    return False


def main():
    print("=" * 80)
    print("  STEP 1: STARTING TARGET FLASK MICROSERVICE (http://127.0.0.1:5000)")
    print("=" * 80)
    
    app_proc = subprocess.Popen(
        [sys.executable, os.path.join(demo_dir, "app.py")],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    try:
        if not wait_for_server("http://127.0.0.1:5000/"):
            print("Failed to start Flask app.")
            return

        print("✓ Flask app is UP and healthy on port 5000.\n")
        time.sleep(1)

        print("=" * 80)
        print("  STEP 2: FLOODING MICROSERVICE WITH CONCURRENT LOAD TO CAUSE CRASH")
        print("=" * 80)

        # Run stress test
        subprocess.run([sys.executable, os.path.join(demo_dir, "stress_test.py")])

        time.sleep(1)

        print("\n" + "=" * 80)
        print("  STEP 3: CLOUDSENTINEL AGENTS AUTONOMOUSLY ANALYZE CRASH LOGS")
        print("=" * 80)

        # Run agents on crash logs
        subprocess.run([sys.executable, os.path.join(demo_dir, "run_agents_on_crash.py")])

    finally:
        print("\nCleaning up: shutting down Flask test process...")
        app_proc.terminate()
        app_proc.wait()
        print("Done.")


if __name__ == "__main__":
    main()
