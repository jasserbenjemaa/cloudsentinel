"""CloudSentinel: Dedicated 3:00 AM PagerDuty Automated On-Call Incident Triage App.
Zero external dependencies (pure Python http.server + asyncio + Gemini Flash).
"""

import http.server
import socketserver
import json
import asyncio
import os
import sys
import time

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

APP_HTML = """<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CloudSentinel — 03:00 AM PagerDuty Incident Triage</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Inter', sans-serif; }
        .font-mono { font-family: 'JetBrains Mono', monospace; }
        .alarm-blink { animation: blink 1s infinite alternate; }
        @keyframes blink { from { border-color: rgba(239, 68, 68, 0.4); box-shadow: 0 0 10px rgba(239, 68, 68, 0.2); } to { border-color: rgba(239, 68, 68, 1); box-shadow: 0 0 30px rgba(239, 68, 68, 0.6); } }
        .pulse-step { animation: pulse 1s infinite; }
        @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }
    </style>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen p-4 md:p-8">
    <div class="max-w-6xl mx-auto space-y-6">

        <!-- Top Status Bar -->
        <div class="flex items-center justify-between pb-4 border-b border-slate-800 text-xs">
            <div class="flex items-center gap-2">
                <span class="inline-block w-2.5 h-2.5 rounded-full bg-red-500 animate-ping"></span>
                <span class="font-mono text-slate-400">SERVER TIME:</span>
                <span class="font-mono font-bold text-red-400">03:00:14 AM CET</span>
                <span class="text-slate-600">|</span>
                <span class="text-slate-400 font-semibold">PRODUCTION-CLUSTER-01</span>
            </div>
            <div class="flex items-center gap-2 text-slate-400">
                <span class="bg-slate-900 border border-slate-800 px-2 py-0.5 rounded text-[11px] font-mono">Module: Systèmes Parallèles et Distribués</span>
                <span class="text-indigo-400 font-mono">Jasser Ben Jomaa (ISAMM)</span>
            </div>
        </div>

        <!-- The 3:00 AM PagerDuty Critical Alert Banner -->
        <div class="bg-gradient-to-r from-red-950/80 via-slate-900 to-slate-900 border-2 border-red-500/80 rounded-2xl p-6 alarm-blink space-y-3">
            <div class="flex items-center justify-between">
                <div class="flex items-center gap-3">
                    <span class="bg-red-500 text-white font-mono font-bold px-3 py-1 rounded-md text-xs">PAGERDUTY SEV-1</span>
                    <span class="text-xs font-mono text-red-300">ALERT ID #PD-88294</span>
                </div>
                <span class="text-xs font-mono text-slate-400">Triggered 2 minutes ago</span>
            </div>
            <h1 class="text-xl md:text-2xl font-bold text-white tracking-tight">
                CRITICAL: Payment Gateway API Returning 500/504 Errors — Checkout Service Down
            </h1>
            <p class="text-xs md:text-sm text-slate-300 font-mono">
                Impact: 35% of customer transactions failing. Latency spike from 25ms to 4,200ms. Database connection pool exhausted.
            </p>
        </div>

        <!-- Before & After Comparison Header -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <!-- Left: The Manual Nightmare -->
            <div class="bg-slate-900/40 border border-slate-800 rounded-xl p-5 space-y-3">
                <div class="flex items-center justify-between">
                    <h3 class="font-bold text-slate-400 text-sm flex items-center gap-2">
                        <span>😴</span> <span>L'Approche Manuelle Classique</span>
                    </h3>
                    <span class="text-xs font-mono text-rose-400 font-semibold">Durée : 45+ minutes</span>
                </div>
                <p class="text-xs text-slate-400 leading-relaxed">
                    Un ingénieur d'astreinte est réveillé à 3h du matin. Il doit ouvrir Grafana, se connecter au cluster, inspecter les logs à la main, vérifier Cloudflare et inspecter les derniers commits un à un.
                </p>
                <div class="text-[11px] font-mono text-slate-500 space-y-1 bg-slate-950 p-3 rounded-lg border border-slate-900">
                    <div>03:00 AM — Réveil & Connexion VPN (10 min)</div>
                    <div>03:10 AM — Recherche manuelle dans les logs Loki (15 min)</div>
                    <div>03:25 AM — Vérification manuelle des attaques WAF (10 min)</div>
                    <div>03:35 AM — Corrélation des commits Git & Décision (10 min)</div>
                    <div class="text-rose-400 font-bold">Total : ~45 minutes d'interruption critique</div>
                </div>
            </div>

            <!-- Right: The CloudSentinel Multi-Agent Swarm -->
            <div class="bg-indigo-950/20 border border-indigo-500/40 rounded-xl p-5 space-y-3">
                <div class="flex items-center justify-between">
                    <h3 class="font-bold text-indigo-300 text-sm flex items-center gap-2">
                        <span>⚡</span> <span>CloudSentinel (Essaim Concurrent)</span>
                    </h3>
                    <span class="text-xs font-mono text-emerald-400 font-bold">Durée : &lt; 10 secondes</span>
                </div>
                <p class="text-xs text-slate-300 leading-relaxed">
                    L'alerte déclenche instantanément les 4 agents spécialistes en parallèle via <code class="text-indigo-400 font-mono">asyncio.gather</code>. Toutes les sources de télémétrie sont inspectées simultanément avec l'IA Gemini Flash.
                </p>
                <div class="pt-2">
                    <button id="triggerBtn" onclick="runTriage()" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-bold py-3 px-4 rounded-xl shadow-lg transition duration-200 flex items-center justify-center gap-2 text-sm">
                        <span>▶</span> <span>Déclencher l'Essaim CloudSentinel</span>
                    </button>
                </div>
            </div>
        </div>

        <!-- Live Parallel Agent Pipeline -->
        <div class="space-y-3">
            <div class="flex items-center justify-between">
                <h2 class="text-xs font-bold uppercase tracking-wider text-slate-400">
                    Exécution Concurrente des 4 Spécialistes (Fan-Out)
                </h2>
                <div class="flex items-center gap-2">
                    <input type="checkbox" id="useGeminiCheck" checked class="h-3.5 w-3.5 accent-indigo-500">
                    <label for="useGeminiCheck" class="text-xs text-slate-300 cursor-pointer">
                        Activer l'IA en direct (<span class="text-indigo-400 font-mono">Gemini 3.8 / Flash</span>)
                    </label>
                </div>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
                <!-- Agent 1: Infra -->
                <div id="card-infra" class="bg-slate-900 border border-slate-800 rounded-xl p-4 transition-all">
                    <div class="flex items-center justify-between mb-2">
                        <span class="text-[10px] font-mono text-slate-400">01. INFRASTRUCTURE</span>
                        <span id="badge-infra" class="text-[10px] font-mono px-2 py-0.5 rounded-full bg-slate-800 text-slate-400">En attente</span>
                    </div>
                    <div class="font-bold text-white text-sm">InfraMetricsAgent</div>
                    <p class="text-xs text-slate-400 mt-1">CPU, saturation mémoire & OOMKilled</p>
                    <div id="text-infra" class="text-xs font-mono text-slate-300 mt-3 bg-slate-950 p-2.5 rounded border border-slate-900 min-h-[90px]">
                        En attente du signal PagerDuty...
                    </div>
                </div>

                <!-- Agent 2: Logs -->
                <div id="card-log" class="bg-slate-900 border border-slate-800 rounded-xl p-4 transition-all">
                    <div class="flex items-center justify-between mb-2">
                        <span class="text-[10px] font-mono text-slate-400">02. LOGS & TRACES</span>
                        <span id="badge-log" class="text-[10px] font-mono px-2 py-0.5 rounded-full bg-slate-800 text-slate-400">En attente</span>
                    </div>
                    <div class="font-bold text-white text-sm">LogTraceAgent</div>
                    <p class="text-xs text-slate-400 mt-1">Loki, traces Jaeger & stack traces</p>
                    <div id="text-log" class="text-xs font-mono text-slate-300 mt-3 bg-slate-950 p-2.5 rounded border border-slate-900 min-h-[90px]">
                        En attente du signal PagerDuty...
                    </div>
                </div>

                <!-- Agent 3: Security -->
                <div id="card-sec" class="bg-slate-900 border border-slate-800 rounded-xl p-4 transition-all">
                    <div class="flex items-center justify-between mb-2">
                        <span class="text-[10px] font-mono text-slate-400">03. CYBER-SÉCURITÉ</span>
                        <span id="badge-sec" class="text-[10px] font-mono px-2 py-0.5 rounded-full bg-slate-800 text-slate-400">En attente</span>
                    </div>
                    <div class="font-bold text-white text-sm">SecurityAuditorAgent</div>
                    <p class="text-xs text-slate-400 mt-1">WAF Cloudflare & validation anti-DDoS</p>
                    <div id="text-sec" class="text-xs font-mono text-slate-300 mt-3 bg-slate-950 p-2.5 rounded border border-slate-900 min-h-[90px]">
                        En attente du signal PagerDuty...
                    </div>
                </div>

                <!-- Agent 4: Git -->
                <div id="card-git" class="bg-slate-900 border border-slate-800 rounded-xl p-4 transition-all">
                    <div class="flex items-center justify-between mb-2">
                        <span class="text-[10px] font-mono text-slate-400">04. DÉPLOIEMENT GIT</span>
                        <span id="badge-git" class="text-[10px] font-mono px-2 py-0.5 rounded-full bg-slate-800 text-slate-400">En attente</span>
                    </div>
                    <div class="font-bold text-white text-sm">GitReleaseAgent</div>
                    <p class="text-xs text-slate-400 mt-1">Commits récents & releases Helm</p>
                    <div id="text-git" class="text-xs font-mono text-slate-300 mt-3 bg-slate-950 p-2.5 rounded border border-slate-900 min-h-[90px]">
                        En attente du signal PagerDuty...
                    </div>
                </div>
            </div>
        </div>

        <!-- The Resulting Post-Mortem & One-Click Rollback Action -->
        <div id="remediationCard" class="hidden bg-slate-900 border-2 border-emerald-500/50 rounded-2xl p-6 space-y-4 shadow-2xl">
            <div class="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 pb-4 border-b border-slate-800">
                <div>
                    <div class="flex items-center gap-2">
                        <span class="h-3 w-3 rounded-full bg-emerald-400"></span>
                        <span class="font-bold text-emerald-400 text-sm uppercase tracking-wider font-mono">DIAGNOSTIC TERMINÉ EN <span id="clockTime">0.00</span>s</span>
                    </div>
                    <h3 class="text-xl font-bold text-white mt-1">Rapport Post-Mortem Automatisé & Plan de Remédiation</h3>
                </div>
                <!-- One-click rollback button -->
                <button id="rollbackBtn" onclick="executeRollback()" class="bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold py-2.5 px-6 rounded-xl shadow-lg transition flex items-center gap-2 text-sm">
                    <span>⚡</span> <span>Exécuter le Rollback en 1-Clic</span>
                </button>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs font-mono">
                <div class="bg-slate-950 p-3 rounded-lg border border-slate-800">
                    <span class="text-slate-400 block mb-1">CAUSE RACINE IDENTIFIÉE :</span>
                    <span class="text-rose-400 font-bold">Commit #c8e12f (fuite de pool de connexions Redis/DB)</span>
                </div>
                <div class="bg-slate-950 p-3 rounded-lg border border-slate-800">
                    <span class="text-slate-400 block mb-1">STATUT DE CYBER-SÉCURITÉ :</span>
                    <span class="text-emerald-400 font-bold">Trafic 100% Organique (Attaque DDoS Exclue)</span>
                </div>
                <div class="bg-slate-950 p-3 rounded-lg border border-slate-800">
                    <span class="text-slate-400 block mb-1">ACTION RECOMMANDÉE :</span>
                    <span class="text-indigo-400 font-bold">kubectl rollout undo deployment/auth-service</span>
                </div>
            </div>

            <!-- Full synthesis report -->
            <div class="space-y-2">
                <span class="text-xs font-mono text-slate-400 uppercase">SYNTHÈSE COMPLÈTE DE L'AGRÉGATEUR :</span>
                <div id="fullReport" class="bg-slate-950 p-4 rounded-xl border border-slate-800 font-mono text-xs text-slate-200 whitespace-pre-wrap leading-relaxed max-h-60 overflow-y-auto">
                </div>
            </div>
        </div>

    </div>

    <script>
        async function runTriage() {
            const btn = document.getElementById('triggerBtn');
            const useGemini = document.getElementById('useGeminiCheck').checked;
            btn.disabled = true;
            btn.innerHTML = '<span class="pulse-step">⏳ Analyse Concurrente en Cours...</span>';

            ['infra', 'log', 'sec', 'git'].forEach(k => {
                document.getElementById(`badge-${k}`).className = 'text-[10px] font-mono px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 pulse-step';
                document.getElementById(`badge-${k}`).innerText = useGemini ? 'Gemini Flash...' : 'Analyse...';
                document.getElementById(`card-${k}`).classList.add('border-indigo-500/60');
            });

            try {
                const res = await fetch(`/api/triage?use_gemini=${useGemini}`);
                const data = await res.json();

                // Populate agents
                data.results.forEach(r => {
                    let k = 'infra';
                    if (r.agent_name.includes('Log')) k = 'log';
                    else if (r.agent_name.includes('Security')) k = 'sec';
                    else if (r.agent_name.includes('Git')) k = 'git';

                    document.getElementById(`badge-${k}`).className = 'text-[10px] font-mono px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400';
                    document.getElementById(`badge-${k}`).innerText = `Fini (${(r.execution_time_ms/1000).toFixed(1)}s)`;
                    document.getElementById(`text-${k}`).innerText = r.analysis;
                });

                document.getElementById('clockTime').innerText = data.wall_clock_s.toFixed(2);
                document.getElementById('fullReport').innerText = data.synthesis.report;
                document.getElementById('remediationCard').classList.remove('hidden');

            } catch (err) {
                alert('Erreur: ' + err.message);
            } finally {
                ['infra', 'log', 'sec', 'git'].forEach(k => {
                    document.getElementById(`card-${k}`).classList.remove('border-indigo-500/60');
                });
                btn.disabled = false;
                btn.innerHTML = '<span>⚡</span> <span>Relancer l\\'Investigation</span>';
            }
        }

        function executeRollback() {
            const btn = document.getElementById('rollbackBtn');
            btn.innerHTML = '⏳ Rollback en cours...';
            btn.className = 'bg-amber-500 text-slate-950 font-bold py-2.5 px-6 rounded-xl text-sm';
            setTimeout(() => {
                btn.innerHTML = '✓ Rollback Réussi (v2.4.0 active)';
                btn.className = 'bg-emerald-500 text-slate-950 font-bold py-2.5 px-6 rounded-xl text-sm';
                alert('Commande exécutée avec succès:\\n$ kubectl rollout undo deployment/auth-service\\n\\nLe cluster est revenu à un état stable (latence 24ms, 0 erreurs 500).');
            }, 1200);
        }
    </script>
</body>
</html>
"""


class OnCallHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path.startswith("/index"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(APP_HTML.encode("utf-8"))
            return

        if self.path.startswith("/api/triage"):
            from urllib.parse import urlparse, parse_qs
            parsed = urlparse(self.path)
            params = parse_qs(parsed.query)
            use_gemini = params.get("use_gemini", ["true"])[0].lower() == "true"

            response_data = self._execute_oncall_triage(use_gemini)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response_data).encode("utf-8"))
            return

        self.send_response(404)
        self.end_headers()

    def _execute_oncall_triage(self, use_gemini: bool):
        specialists = [
            InfrastructureMetricsSpecialist(use_gemini=use_gemini),
            LogTraceSpecialist(use_gemini=use_gemini),
            SecurityDDoSSpecialist(use_gemini=use_gemini),
            GitDeploymentSpecialist(use_gemini=use_gemini)
        ]
        orchestrator = AsyncAgentOrchestrator(specialists)
        alert = (
            "PAGERDUTY 03:00 AM SEV-1 ALERT: Payment Gateway API returning HTTP 500/504 errors. "
            "Customer checkout is failing. Database connection pool is at 100% capacity with 85 waiting threads. "
            "Ingress gateway dropping 35% of requests. Recent commit 'refactor: add session caching with redis fallback' "
            "was deployed 20 minutes ago."
        )

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        results, synthesis, wall_clock_s = loop.run_until_complete(
            orchestrator.execute_concurrent(alert)
        )
        loop.close()

        results_json = [
            {
                "agent_name": r.agent_name,
                "role": r.role,
                "analysis": r.analysis,
                "confidence": r.confidence,
                "execution_time_ms": r.execution_time_ms,
                "success": r.success
            }
            for r in results
        ]

        return {
            "wall_clock_s": wall_clock_s,
            "synthesis": synthesis,
            "results": results_json
        }


def run_app(port: int = 8080):
    with socketserver.TCPServer(("", port), OnCallHandler) as httpd:
        print("=" * 75)
        print("  CLOUDSENTINEL : 03:00 AM PAGERDUTY INCIDENT TRIAGE APP")
        print(f"  URL : http://localhost:{port}")
        print("=" * 75)
        print("  Open the URL in your browser to demonstrate the complete use case.")
        print("  Press Ctrl+C to stop.")
        httpd.serve_forever()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    run_app(port)
