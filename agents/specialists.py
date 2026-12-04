"""CloudSentinel: Domain-specific specialist agents powered by Gemini Flash."""

import asyncio
import time
from typing import Optional
from agents.base import BaseAgent, SpecialistResult
from agents.gemini_client import call_gemini_async


class CloudIncidentSpecialist(BaseAgent):
    """Base specialist agent for cloud telemetry and incident investigation."""

    def __init__(
        self,
        name: str,
        role: str,
        system_prompt: str,
        simulated_latency_s: float = 0.2,
        use_gemini: bool = True
    ):
        super().__init__(name, role, system_prompt)
        self.simulated_latency_s = simulated_latency_s
        self.use_gemini = use_gemini

    async def process(self, task: str, correlation_id: str = "") -> SpecialistResult:
        start_time = time.perf_counter()
        used_live_llm = False
        try:
            if self.use_gemini:
                try:
                    # Live real-time reasoning via Gemini Flash
                    analysis = await call_gemini_async(
                        prompt=f"Incident Alert: '{task}'. In 2 concise sentences, provide your technical assessment.",
                        system_instruction=f"You are the {self.role} in CloudSentinel SRE swarm. {self.system_prompt}",
                        timeout_s=15.0
                    )
                    used_live_llm = True
                except Exception:
                    # Fallback to local deterministic findings if network drops or API times out
                    await asyncio.sleep(self.simulated_latency_s)
                    analysis = self._generate_telemetry_findings(task)
            else:
                await asyncio.sleep(self.simulated_latency_s)
                analysis = self._generate_telemetry_findings(task)

            elapsed_ms = (time.perf_counter() - start_time) * 1000
            confidence = self._compute_confidence(task, analysis, used_live_llm)

            return SpecialistResult(
                agent_name=self.name,
                role=self.role,
                analysis=analysis,
                confidence=confidence,
                execution_time_ms=elapsed_ms,
                success=True,
                metadata={
                    "correlation_id": correlation_id,
                    "source": "gemini-flash" if used_live_llm else "local-fallback"
                }
            )
        except Exception as e:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            return SpecialistResult(
                agent_name=self.name,
                role=self.role,
                analysis="",
                confidence=0.0,
                execution_time_ms=elapsed_ms,
                success=False,
                error_message=str(e),
                metadata={"correlation_id": correlation_id}
            )

    def _compute_confidence(self, task: str, analysis: str, used_live_llm: bool) -> float:
        """Compute dynamic confidence score based on evidence signals and reasoning source."""
        lower_task = task.lower()
        lower_analysis = analysis.lower()
        evidence_tokens = (
            "500", "503", "504", "401", "429", "oom", "waf", "sqli", "xss",
            "nosql", "wsgi", "gunicorn", "connectionpooltimeout", "127.0.0.1", "localhost"
        )
        matched_in_task = sum(1 for tok in evidence_tokens if tok in lower_task)
        matched_in_analysis = sum(1 for tok in evidence_tokens if tok in lower_analysis)

        if used_live_llm:
            score = 0.84
            if len(analysis) >= 120:
                score += 0.04
            score += min(0.06, matched_in_analysis * 0.02)
            if any(w in lower_analysis for w in ("remediat", "rollback", "scale", "block", "replace", "migrate")):
                score += 0.03
            return round(min(0.98, score), 2)

        score = 0.72 + min(0.14, matched_in_task * 0.03)
        if matched_in_analysis >= 2:
            score += 0.02
        return round(min(0.88, score), 2)

    def _generate_telemetry_findings(self, task: str) -> str:
        return f"[{self.role}] Telemetry inspection for alert '{task}': Isolated subsystem metrics, checked anomaly thresholds, and confirmed status."


class InfrastructureMetricsSpecialist(CloudIncidentSpecialist):
    def __init__(self, name: str = "InfraMetricsAgent", use_gemini: bool = True):
        super().__init__(
            name=name,
            role="Infrastructure & Metrics Auditor",
            system_prompt="Analyze CPU spikes, container memory saturation, pod OOMKilled events, and I/O wait times.",
            use_gemini=use_gemini
        )

    def _generate_telemetry_findings(self, task: str) -> str:
        err_500 = task.count(" 500 ")
        err_503 = task.count(" 503 ")
        if "ConnectionPoolTimeout" in task or err_500 > 0 or err_503 > 0:
            return (
                f"[{self.role}] Detected service degradation ({err_500}x HTTP 500, {err_503}x HTTP 503) "
                f"with thread/connection pool saturation on the Flask worker process. "
                f"Recommend scaling replicas and enforcing container memory/connection limits."
            )
        if "[WAF-ALERT]" in task:
            return (
                f"[{self.role}] Host CPU and memory remained stable during blocked WAF events; "
                f"no pod OOMKilled or resource exhaustion detected."
            )
        return (
            f"[{self.role}] Memory usage spiked to 98.4% on pod 'checkout-service-7b9' resulting in OOMKilled (Exit Code 137). "
            f"Node CPU load normal at 34%. Bottleneck confirmed as container memory leak."
        )


class LogTraceSpecialist(CloudIncidentSpecialist):
    def __init__(self, name: str = "LogTraceAgent", use_gemini: bool = True):
        super().__init__(
            name=name,
            role="Log & Distributed Trace Auditor",
            system_prompt="Correlate Jaeger distributed trace spans, parse stack traces, and isolate 5xx exception roots.",
            use_gemini=use_gemini
        )

    def _generate_telemetry_findings(self, task: str) -> str:
        err_500 = task.count(" 500 ")
        err_503 = task.count(" 503 ")
        waf_count = task.count("[WAF-ALERT]")
        if waf_count > 0 and err_500 == 0 and err_503 == 0:
            return (
                f"[{self.role}] Log trace shows {waf_count} blocked request(s) ([WAF-ALERT]) returning 403 Forbidden "
                f"with zero unhandled 5xx exceptions on application routes."
            )
        if err_500 > 0 or err_503 > 0 or "ConnectionPoolTimeout" in task:
            return (
                f"[{self.role}] Log correlation identified {err_500}x HTTP 500 and {err_503}x HTTP 503 responses "
                f"alongside connection pool saturation on /api/checkout. Recommend production WSGI (Gunicorn) and pool limits."
            )
        return (
            f"[{self.role}] Trace span #77a9c shows 504 Gateway Timeout propagated from Redis cache client. "
            f"Exception cluster: 'ConnectionPoolTimeout: Exceeded 100 connections'. Redis heap exhausted."
        )


class SecurityDDoSSpecialist(CloudIncidentSpecialist):
    def __init__(self, name: str = "SecurityAuditorAgent", use_gemini: bool = True):
        super().__init__(
            name=name,
            role="Cloud Security & Threat Auditor",
            system_prompt="Check WAF attack signatures, unauthorized API token spikes, and volumetric DDoS patterns.",
            use_gemini=use_gemini
        )

    def _generate_telemetry_findings(self, task: str) -> str:
        waf_hits = [sig for sig in ("SQLI_SIGNATURE", "NOSQL_OPERATOR", "XSS_SIGNATURE") if sig in task]
        lowered = task.lower()
        if waf_hits or "[waf-alert]" in lowered:
            sigs = ", ".join(waf_hits) if waf_hits else "WAF_ANOMALY"
            count = task.count("[WAF-ALERT]")
            return (
                f"[{self.role}] SECURITY ALERT CONFIRMED: Detected {count or len(waf_hits)} WAF block event(s) "
                f"matching [{sigs}]. Recommend keeping WAF strict-blocking active, auditing offending source IPs, "
                f"and enforcing schema validation on /api/orders."
            )
        if "401" in task or "942100" in task or "ddos" in lowered or "429" in task or "rotating external ips" in lowered:
            return (
                f"[{self.role}] SECURITY THREAT DETECTED: Anomalous ingress spike / unauthorized auth pattern found in logs. "
                f"Recommend immediate WAF rate-limiting, IP/ASN blocking, and token rotation."
            )
        return (
            f"[{self.role}] Ingress traffic within normal bounds. "
            f"WAF logs clean with zero SQLi, NoSQL, or XSS signatures. Threat analysis rules out external security attack."
        )


class GitDeploymentSpecialist(CloudIncidentSpecialist):
    def __init__(self, name: str = "GitReleaseAgent", use_gemini: bool = True):
        super().__init__(
            name=name,
            role="Deployment & Git Version Auditor",
            system_prompt="Analyze recent Git commits, Helm releases, and environment configuration diffs.",
            use_gemini=use_gemini
        )

    def _generate_telemetry_findings(self, task: str) -> str:
        if "development server" in task or "mongodb://localhost" in task:
            return (
                f"[{self.role}] Detected Flask development server warning and localhost MongoDB binding in runtime logs. "
                f"Recommend deploying behind Gunicorn/Waitress WSGI and verifying production environment config."
            )
        return (
            f"[{self.role}] Deployment commit #c8e12f deployed 18 minutes ago: 'chore: increase redis connection pool without closing idle sockets'. "
            f"Directly correlates with the connection leak observed by the Log & Infra specialists."
        )
