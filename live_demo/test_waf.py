"""Developer QA test for CloudSentinel's defensive WAF rules (NOSQL_OPERATOR & XSS_SIGNATURE)."""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import app as target_app


def run_waf_qa_checks():
    client = target_app.app.test_client()

    print("=" * 70)
    print("  CLOUDSENTINEL WAF QA TEST (In-Process Flask test_client)")
    print("=" * 70)

    # 1. Normal request
    r_ok = client.get("/api/orders")
    assert r_ok.status_code == 200, f"Expected 200, got {r_ok.status_code}"
    print(f"[✓] Normal GET /api/orders -> {r_ok.status_code} OK")

    # 2. NOSQL_OPERATOR check
    r_nosql = client.post("/api/orders", json={"customer": {"$ne": None}})
    data_nosql = r_nosql.get_json()
    assert r_nosql.status_code == 403 and data_nosql.get("waf_rule") == "NOSQL_OPERATOR"
    print(f"[✓] NOSQL_OPERATOR blocked -> {r_nosql.status_code} ({data_nosql['waf_rule']})")

    # 3. XSS_SIGNATURE check
    r_xss = client.post("/api/orders", json={"customer": "qa", "item": "<script>alert(1)</script>"})
    data_xss = r_xss.get_json()
    assert r_xss.status_code == 403 and data_xss.get("waf_rule") == "XSS_SIGNATURE"
    print(f"[✓] XSS_SIGNATURE blocked  -> {r_xss.status_code} ({data_xss['waf_rule']})")

    print("\nWAF alerts have been logged to live_demo/logs/app.log.")
    print("You can now run `python run_agents_on_crash.py` to see SecurityAuditorAgent analyze them.")


if __name__ == "__main__":
    run_waf_qa_checks()
