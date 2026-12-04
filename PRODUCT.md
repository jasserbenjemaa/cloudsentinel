# Product

<!-- impeccable:product-schema 1 -->

## Platform

slides

## Stack

Python (`python-pptx`) generating a standalone `.pptx` presentation (`CloudSentinel_ISAMM_2026_2027.pptx`), delivered via `generate_presentation.py` with bespoke visual assets in `presentation_assets/`.

## Users

- **Primary Audience:** Academic evaluation jury (Dr. Ebdelli Mounira) and engineering peers in the *Parallel & Distributed Systems* (2026–2027) module at ISAMM — University of Manouba.
- **Presenter:** Jasser Ben Jomaa (Group 2).
- **Situation:** Live project defense / presentation where the presenter explains CloudSentinel's architecture, concurrency engines, live crash triage pipeline, and empirical speedup without showing raw source code on slides.

## Product Purpose

CloudSentinel is a concurrent and distributed multi-agent incident diagnosis system for cloud microservices. When a critical Sev-1 outage occurs (such as HTTP 500/504 cascades or container `OOMKilled`), CloudSentinel replaces slow sequential investigation with an autonomous swarm of 4 domain specialists coordinated across four Python concurrency paradigms (`asyncio`, `ThreadPoolExecutor`, `ProcessPoolExecutor`, and an async Pub/Sub `MessageBroker` with a Dead Letter Queue), validated on a live Flask/MongoDB crash triage demo with Gemini Flash reasoning and semantic log embeddings.

## Positioning

Instead of serial manual lookups across disconnected tools, CloudSentinel unifies asynchronous agent fan-out/fan-in, multi-threaded telemetry I/O, multi-core CPU log vectorization, and fault-isolated Pub/Sub queuing into one resilient diagnostic pipeline with multi-key Gemini Flash rotation and deterministic offline fallback.

## Operating Context

- **Core Orchestration & Concurrency:** `agents/` (`InfrastructureMetricsSpecialist`, `LogTraceSpecialist`, `SecurityDDoSSpecialist`, `GitDeploymentSpecialist`, `SynthesisAggregator`) and `concurrency/` (`AsyncAgentOrchestrator`, `ConcurrentToolExecutor`, `ParallelProcessor`, `AsyncMessageBroker`).
- **Live Demo & Triage Pipeline:** `live_demo/` (Flask + MongoDB CRUD microservice with in-memory fallback, WAF inspection, load stress generator `stress_test.py`, semantic cosine-similarity log ranking via Gemini embeddings in `run_agents_on_crash.py`, plus `oncall_app.py` and `web_dashboard.py`).
- **Empirical Validation:** `benchmark/concurrency_benchmark.py` and `tests/test_concurrency.py` (6/6 passing unit tests) + `tests/test_live_demo_embeddings.py`.

## Capabilities and Constraints

- **Presentation Format:** PowerPoint (`.pptx`) only, in English.
- **Coverage:** Full project scope — core concurrency & multi-agent architecture AND the live Flask/Gemini crash triage demo.
- **Strict Visual Rule:** Zero source code blocks in the slides; explain concepts as much as possible through bespoke photography and visual scenes.
- **Visual Inspiration:** Swiss-technical architectural clarity inspired by Stratum (`https://impeccable.style/gallery/view/12383c9fd1f15e94/`).

## Evidence on Hand

- Verified `6/6` passing unit tests in `tests/test_concurrency.py` (`python tests/run_tests.py`, 12.285s).
- Verified live 8-core benchmark (`python run_project.py bench`):
  - Multi-Agent (`asyncio` + live Gemini Flash): `27.8926s` sequential vs `9.9583s` concurrent (`2.80x` speedup, `70.0%` efficiency).
  - Telemetry (`ThreadPoolExecutor`, 4 workers): `0.6019s` sequential vs `0.1520s` concurrent (`3.96x` speedup, `99.0%` efficiency).
  - Log Vectors (`ProcessPoolExecutor`, 4 small chunks): `0.5475s` sequential vs `0.6342s` parallel (`0.86x`, demonstrating real IPC spawn overhead on small batches).
- Verified offline/batch README reference figures (8-core machine):
  - Multi-Agents Triage (`asyncio`, simulated latency): `0.8236s` → `0.2159s` (`3.81x` speedup, `95.4%` efficiency).
  - Telemetry SRE (`ThreadPoolExecutor`): `0.6023s` → `0.1542s` (`3.91x` speedup, `97.7%` efficiency).
  - Log Clustering (`ProcessPoolExecutor`, heavy batch): `2.6121s` → `1.8000s` (`1.45x` speedup, `36.3%` efficiency).

## Product Principles

1. **Explain visually, never with code:** Every architectural concept is carried by purposeful photography and spatial diagrams rather than code listings.
2. **One cohesive architectural world:** Bright cool-paper canvas, hairline grid structure, restrained cobalt accents, and crisp typographic scale jumps.
3. **Empirical honesty:** Report real measured speedups, including IPC overhead trade-offs on small multiprocessing workloads.
4. **End-to-end clarity:** Connect the four concurrency engines directly to the live Flask crash triage story.
