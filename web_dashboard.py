"""CloudSentinel: Interactive Web Dashboard & Live Demo Server.
Uses pure Python standard library (http.server + asyncio). Zero external dependencies.
"""

import http.server
import socketserver
import json
import asyncio
import time
import os
import sys
import threading

# Add root directory to sys.path
root_dir = os.path.abspath(os.path.dirname(__file__))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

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
from agents.base import AgentMessage


HTML_PAGE = """<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CloudSentinel — Live Interactive Demo</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Inter', sans-serif; }
        pre, code, .font-mono { font-family: 'JetBrains Mono', monospace; }
        .pulse-running { animation: pulse 1.2s infinite; }
        @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }
    </style>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen p-4 md:p-8">
    <div class="max-w-6xl mx-auto space-y-6">
        <!-- Header -->
        <header class="flex flex-col md:flex-row justify-between items-start md:items-center pb-6 border-b border-slate-800 gap-4">
            <div>
                <div class="flex items-center gap-3">
                    <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                        Projet Systèmes Parallèles et Distribués
                    </span>
                    <span class="text-xs text-slate-400">ISAMM — Dr. Ebdelli Mounira</span>
                </div>
                <h1 class="text-2xl md:text-3xl font-bold tracking-tight text-white mt-1">
                    CloudSentinel <span class="text-indigo-400 font-mono text-xl">v2.4</span>
                </h1>
                <p class="text-sm text-slate-400">
                    Système Multi-Agents Concurrent et Distribué pour le Diagnostic d'Incidents Cloud
                </p>
            </div>
            <div class="flex items-center gap-2">
                <span class="h-2.5 w-2.5 rounded-full bg-emerald-400 animate-ping"></span>
                <span class="text-xs font-mono text-emerald-400">Live Orchestrator Ready</span>
            </div>
        </header>

        <!-- Controls Section -->
        <section class="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg space-y-4">
            <h2 class="text-sm font-semibold uppercase tracking-wider text-slate-400">Configuration de l'Incident & Concurrence</h2>
            <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                    <label class="block text-xs text-slate-300 font-medium mb-1">Scénario d'Incident :</label>
                    <select id="scenario" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:ring-2 focus:ring-indigo-500">
                        <option value="normal">[Sev-1] 504 Timeout & Redis OOMKilled (Normal 4 Agents)</option>
                        <option value="timeout">[Sev-2] Panne Réseau Loki (Délai d'expiration / Timeout)</option>
                        <option value="dlq">[Critical] Paquet Corrompu (Dead Letter Queue Quarantaine)</option>
                    </select>
                </div>
                <div>
                    <label class="block text-xs text-slate-300 font-medium mb-1">Mode d'Exécution :</label>
                    <select id="mode" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:ring-2 focus:ring-indigo-500">
                        <option value="concurrent">⚡ Parallèle Concurrent (asyncio.gather)</option>
                        <option value="sequential">🐢 Séquentiel Classique (Boucle Synchrone)</option>
                        <option value="compare">📊 Benchmark Comparatif Live (Speedup)</option>
                    </select>
                </div>
                <div class="flex items-end">
                    <button id="runBtn" onclick="runSimulation()" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-medium py-2 px-4 rounded-lg transition duration-200 shadow-md flex items-center justify-center gap-2">
                        <span>▶</span> <span>Lancer l'Investigation</span>
                    </button>
                </div>
            </div>
            <div class="flex items-center gap-2 pt-2 border-t border-slate-800">
                <input type="checkbox" id="useGemini" class="h-4 w-4 rounded accent-indigo-500 bg-slate-950 border-slate-700">
                <label for="useGemini" class="text-xs text-slate-300 font-medium cursor-pointer">
                    ✨ Activer l'IA en direct (<span class="text-indigo-400 font-mono">Gemini 3.8 / Flash</span> via .env)
                </label>
                <span class="text-[10px] text-slate-500 font-mono">(Décochez pour le mode simulation ultra-rapide 0.2s)</span>
            </div>
        </section>

        <!-- Real-time Agent Status Cards -->
        <section class="grid grid-cols-1 md:grid-cols-4 gap-4">
            <!-- Agent 1 -->
            <div id="card-infra" class="bg-slate-900 border border-slate-800 rounded-xl p-4 transition-all">
                <div class="flex items-center justify-between mb-2">
                    <span class="text-xs font-mono text-slate-400">Agent 01</span>
                    <span id="badge-infra" class="text-[10px] px-2 py-0.5 rounded-full font-semibold bg-slate-800 text-slate-400">Idle</span>
                </div>
                <h3 class="font-semibold text-white text-sm">InfraMetricsAgent</h3>
                <p class="text-xs text-slate-400 mt-1">Prometheus & Kubernetes Pods</p>
                <div id="time-infra" class="text-xs font-mono text-indigo-400 mt-3">—</div>
            </div>

            <!-- Agent 2 -->
            <div id="card-log" class="bg-slate-900 border border-slate-800 rounded-xl p-4 transition-all">
                <div class="flex items-center justify-between mb-2">
                    <span class="text-xs font-mono text-slate-400">Agent 02</span>
                    <span id="badge-log" class="text-[10px] px-2 py-0.5 rounded-full font-semibold bg-slate-800 text-slate-400">Idle</span>
                </div>
                <h3 class="font-semibold text-white text-sm">LogTraceAgent</h3>
                <p class="text-xs text-slate-400 mt-1">Loki Logs & Jaeger Tracing</p>
                <div id="time-log" class="text-xs font-mono text-indigo-400 mt-3">—</div>
            </div>

            <!-- Agent 3 -->
            <div id="card-sec" class="bg-slate-900 border border-slate-800 rounded-xl p-4 transition-all">
                <div class="flex items-center justify-between mb-2">
                    <span class="text-xs font-mono text-slate-400">Agent 03</span>
                    <span id="badge-sec" class="text-[10px] px-2 py-0.5 rounded-full font-semibold bg-slate-800 text-slate-400">Idle</span>
                </div>
                <h3 class="font-semibold text-white text-sm">SecurityAuditorAgent</h3>
                <p class="text-xs text-slate-400 mt-1">Cloudflare WAF & DDoS Traffic</p>
                <div id="time-sec" class="text-xs font-mono text-indigo-400 mt-3">—</div>
            </div>

            <!-- Agent 4 -->
            <div id="card-git" class="bg-slate-900 border border-slate-800 rounded-xl p-4 transition-all">
                <div class="flex items-center justify-between mb-2">
                    <span class="text-xs font-mono text-slate-400">Agent 04</span>
                    <span id="badge-git" class="text-[10px] px-2 py-0.5 rounded-full font-semibold bg-slate-800 text-slate-400">Idle</span>
                </div>
                <h3 class="font-semibold text-white text-sm">GitReleaseAgent</h3>
                <p class="text-xs text-slate-400 mt-1">GitHub Commits & Helm Diffs</p>
                <div id="time-git" class="text-xs font-mono text-indigo-400 mt-3">—</div>
            </div>
        </section>

        <!-- Benchmark Metrics Panel -->
        <section id="metricsPanel" class="bg-slate-900/80 border border-slate-800 rounded-xl p-5 grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
            <div class="border-r border-slate-800 pr-4">
                <div class="text-xs text-slate-400 uppercase font-mono">Temps d'Exécution</div>
                <div id="execTime" class="text-xl md:text-2xl font-bold font-mono text-white mt-1">0.000 s</div>
            </div>
            <div class="border-r border-slate-800 pr-4">
                <div class="text-xs text-slate-400 uppercase font-mono">Accélération (Speedup)</div>
                <div id="speedupVal" class="text-xl md:text-2xl font-bold font-mono text-emerald-400 mt-1">—</div>
            </div>
            <div class="border-r border-slate-800 pr-4">
                <div class="text-xs text-slate-400 uppercase font-mono">Efficacité Parallèle</div>
                <div id="effVal" class="text-xl md:text-2xl font-bold font-mono text-indigo-400 mt-1">—</div>
            </div>
            <div>
                <div class="text-xs text-slate-400 uppercase font-mono">Statut des Pannes</div>
                <div id="statusVal" class="text-xl md:text-2xl font-bold font-mono text-slate-300 mt-1">Prêt</div>
            </div>
        </section>

        <!-- Synthesis Report Box -->
        <section class="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg">
            <div class="flex items-center justify-between pb-3 border-b border-slate-800">
                <h2 class="text-sm font-semibold uppercase tracking-wider text-slate-300">
                    Rapport de Synthèse de l'Agrégateur Exécutif
                </h2>
                <span id="reportBadge" class="text-xs font-mono text-slate-400">En attente de déclenchement</span>
            </div>
            <div id="reportContent" class="mt-4 text-sm text-slate-300 font-mono whitespace-pre-wrap leading-relaxed max-h-96 overflow-y-auto bg-slate-950 p-4 rounded-lg border border-slate-800">
Cliquez sur "Lancer l'Investigation" pour déclencher la coordination concurrente des agents specialists...
            </div>
        </section>
    </div>

    <script>
        async function runSimulation() {
            const btn = document.getElementById('runBtn');
            const scenario = document.getElementById('scenario').value;
            const mode = document.getElementById('mode').value;
            const useGemini = document.getElementById('useGemini').checked;
            
            btn.disabled = true;
            btn.innerHTML = '<span class="pulse-running">⏳ Investigation en cours...</span>';

            // Set agents to running
            ['infra', 'log', 'sec', 'git'].forEach(k => {
                document.getElementById(`badge-${k}`).className = 'text-[10px] px-2 py-0.5 rounded-full font-semibold bg-amber-500/20 text-amber-300 border border-amber-500/30 pulse-running';
                document.getElementById(`badge-${k}`).innerText = useGemini ? 'Gemini Calling...' : 'Processing...';
                document.getElementById(`card-${k}`).classList.add('border-indigo-500/50');
            });

            try {
                const res = await fetch(`/api/run?scenario=${scenario}&mode=${mode}&use_gemini=${useGemini}`);
                const data = await res.json();

                // Update metric counters
                document.getElementById('execTime').innerText = `${data.wall_clock_s.toFixed(3)} s`;
                if (data.speedup) {
                    document.getElementById('speedupVal').innerText = `${data.speedup.toFixed(2)}x`;
                    document.getElementById('effVal').innerText = `${(data.efficiency * 100).toFixed(1)}%`;
                } else {
                    document.getElementById('speedupVal').innerText = 'Mode Mono';
                    document.getElementById('effVal').innerText = '—';
                }

                // Update agents cards
                data.results.forEach(r => {
                    let k = 'infra';
                    if (r.agent_name.includes('Log')) k = 'log';
                    else if (r.agent_name.includes('Security')) k = 'sec';
                    else if (r.agent_name.includes('Git')) k = 'git';

                    const badge = document.getElementById(`badge-${k}`);
                    const timeEl = document.getElementById(`time-${k}`);

                    if (r.success) {
                        badge.className = 'text-[10px] px-2 py-0.5 rounded-full font-semibold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30';
                        badge.innerText = 'Completed (94%)';
                    } else {
                        badge.className = 'text-[10px] px-2 py-0.5 rounded-full font-semibold bg-rose-500/20 text-rose-400 border border-rose-500/30';
                        badge.innerText = 'Timeout / Échec';
                    }
                    timeEl.innerText = `${r.execution_time_ms.toFixed(1)} ms`;
                });

                document.getElementById('statusVal').innerText = data.synthesis.failed_count === 0 ? 'Normal (0 pannes)' : `${data.synthesis.failed_count} isolée(s)`;
                document.getElementById('reportBadge').innerText = `Synthétisé en ${data.wall_clock_s.toFixed(3)}s`;
                document.getElementById('reportContent').innerText = data.synthesis.report;

            } catch (err) {
                console.error(err);
                document.getElementById('reportContent').innerText = 'Erreur lors de la simulation : ' + err.message;
            } finally {
                ['infra', 'log', 'sec', 'git'].forEach(k => {
                    document.getElementById(`card-${k}`).classList.remove('border-indigo-500/50');
                });
                btn.disabled = false;
                btn.innerHTML = '<span>▶</span> <span>Relancer l\\'Investigation</span>';
            }
        }
    </script>
</body>
</html>
"""


class DashboardRequestHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path.startswith("/index"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))
            return

        if self.path.startswith("/api/run"):
            # Parse parameters
            from urllib.parse import urlparse, parse_qs
            parsed = urlparse(self.path)
            params = parse_qs(parsed.query)
            scenario = params.get("scenario", ["normal"])[0]
            mode = params.get("mode", ["concurrent"])[0]
            use_gemini = params.get("use_gemini", ["false"])[0].lower() == "true"

            response_data = self._execute_scenario(scenario, mode, use_gemini)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response_data).encode("utf-8"))
            return

        self.send_response(404)
        self.end_headers()

    def _execute_scenario(self, scenario: str, mode: str, use_gemini: bool = False):
        # Create fresh agents
        if scenario == "timeout":
            # Simulate Loki log server hanging and exceeding timeout
            specialists = [
                InfrastructureMetricsSpecialist(use_gemini=use_gemini),
                CloudIncidentSpecialist("LogTraceAgent", "Log & Trace Auditor", "Prompt", simulated_latency_s=0.8, use_gemini=False),
                SecurityDDoSSpecialist(use_gemini=use_gemini),
                GitDeploymentSpecialist(use_gemini=use_gemini)
            ]
            timeout_limit = 0.30
        else:
            specialists = [
                InfrastructureMetricsSpecialist(use_gemini=use_gemini),
                LogTraceSpecialist(use_gemini=use_gemini),
                SecurityDDoSSpecialist(use_gemini=use_gemini),
                GitDeploymentSpecialist(use_gemini=use_gemini)
            ]
            timeout_limit = None

        orchestrator = AsyncAgentOrchestrator(specialists)
        task = "ALERT [Sev-1]: 504 Gateway Timeout on microservice-payments | Pod OOMKilled (Exit Code 137)"

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        if mode == "sequential":
            results, synthesis, wall_clock_s = loop.run_until_complete(
                orchestrator.execute_sequential(task)
            )
            speedup = None
            efficiency = None
        elif mode == "compare":
            # Run both to compute real speedup live
            _, _, t_seq = loop.run_until_complete(orchestrator.execute_sequential(task))
            results, synthesis, wall_clock_s = loop.run_until_complete(
                orchestrator.execute_concurrent(task, timeout_seconds=timeout_limit)
            )
            speedup = t_seq / max(wall_clock_s, 0.001)
            efficiency = speedup / 4
        else: # default concurrent
            results, synthesis, wall_clock_s = loop.run_until_complete(
                orchestrator.execute_concurrent(task, timeout_seconds=timeout_limit)
            )
            # Reference sequential calculation for UI comparison
            t_ref_seq = sum(r.execution_time_ms / 1000 for r in results)
            speedup = t_ref_seq / max(wall_clock_s, 0.001)
            efficiency = speedup / 4

        loop.close()

        # Format results for JSON serialization
        results_json = [
            {
                "agent_name": r.agent_name,
                "role": r.role,
                "analysis": r.analysis,
                "confidence": r.confidence,
                "execution_time_ms": r.execution_time_ms,
                "success": r.success,
                "error_message": r.error_message
            }
            for r in results
        ]

        return {
            "scenario": scenario,
            "mode": mode,
            "wall_clock_s": wall_clock_s,
            "speedup": speedup,
            "efficiency": efficiency,
            "synthesis": synthesis,
            "results": results_json
        }


def start_server(port: int = 8000):
    handler = DashboardRequestHandler
    with socketserver.TCPServer(("", port), handler) as httpd:
        print("=" * 70)
        print(f"  CLOUDSENTINEL INTERACTIVE WEB DASHBOARD RUNNING")
        print(f"  URL : http://localhost:{port}")
        print("=" * 70)
        print("  Press Ctrl+C to stop the dashboard server.")
        httpd.serve_forever()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    start_server(port)
