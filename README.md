# CloudSentinel : Système Multi-Agents Concurrent et Distribué pour le Diagnostic et la Résolution d'Incidents Cloud

> **Module :** Systèmes Parallèles et Distribués (2026-2027)  
> **Institution :** Institut Supérieur des Arts Multimédia de la Manouba (ISAMM) — Université de la Manouba  
> **Enseignante :** Dr. Ebdelli Mounira  
> **Étudiant :** Jasser Ben Jomaa (Groupe 2 — Créneau : Mardi 01/12, 15h30 - 17h00)  

---

## 1. Description du Projet & Problématique

Lorsqu'un incident critique (Sev-1) survient sur une plateforme cloud distribuée (ex. cluster Kubernetes, microservices) :
* Une panne comme un `504 Gateway Timeout` ou un `OOMKilled (Exit Code 137)` coûte des milliers de dollars par minute d'interruption.
* Un ingénieur SRE (Site Reliability Engineer) ou un script séquentiel ne peut pas analyser un à un les métriques Prometheus, les 50 000 lignes de logs Loki, les règles WAF et les commits Git récents sans accumuler une latence critique.

**CloudSentinel** résout ce goulot d'étranglement en déployant un essaim d'agents spécialistes autonomes coordonnés par une architecture concurrente et distribuée :
1. **Programmation Asynchrone (`asyncio`) :** Déclenchement simultané (*Fan-out / Fan-in*) de 4 agents spécialistes (Métriques Infra, Logs/Traces, Sécurité DDoS, et Déploiement Git) avec barrières de synchronisation et isolation des délais d'expiration (*timeouts*).
2. **Multithreading (`ThreadPoolExecutor`) :** Interrogation concurrente non-bloquante des API de télémétrie distantes (Prometheus, Grafana Loki, GitHub API, Cloudflare WAF).
3. **Multiprocessing (`ProcessPoolExecutor`) :** Traitement CPU intensif distribué sur les cœurs de la machine physique (tokenisation et calcul vectoriel des clusters d'erreurs dans les logs), contournant le GIL (*Global Interpreter Lock*).
4. **Broker Asynchrone avec Dead Letter Queue (DLQ) :** Routage d'alertes par canaux Publish-Subscribe et mise en quarantaine automatique des alertes corrompues ou instables (*flapping alerts*).

---

## 2. Structure du Projet

```text
concurrent_multi_agent_system/
├── README.md                           # Documentation technique
├── run_project.py                      # Point d'entrée démonstratif et CLI
├── agents/                             # Couche multi-agents autonomes
│   ├── base.py                         # Abstractions BaseAgent, AgentMessage, SpecialistResult
│   ├── specialists.py                  # InfraMetrics, LogTrace, SecurityDDoS, GitRelease
│   └── aggregator.py                   # Synthèse d'incident et détection des lacunes
├── concurrency/                        # Moteurs de concurrence et de parallélisme
│   ├── async_orchestrator.py           # Orchestration asynchrone (asyncio.gather, timeouts)
│   ├── thread_workers.py               # Multithreading I/O pour télémétrie distante
│   ├── process_workers.py              # Calcul CPU multiprocessus pour clustering de logs
│   └── message_broker.py               # Broker de messages avec Dead Letter Queue
├── benchmark/                          # Évaluation empirique et lois d'Amdahl
│   └── concurrency_benchmark.py        # Calcul du Speedup (Sp) et de l'Efficacité (Ep)
└── tests/                              # Suite de validation automatisée
    ├── test_concurrency.py             # 5 tests unitaires (asyncio, multiprocessing, DLQ)
    └── run_tests.py                    # Script de lancement des tests
```

---

## 3. Résultats Empiriques & Accélération (*Speedup*)

Mesures expérimentales obtenues sur machine 8 cœurs :

| Sous-système | Approche Séquentielle | Approche Concurrente | Facteur d'Accélération (*Speedup*) | Efficacité Parallèle |
| :--- | :--- | :--- | :--- | :--- |
| **Multi-Agents Triage (`asyncio`)** | 0.8236 s | **0.2159 s** | **3.81x** | **95.4%** |
| **Télémétrie SRE (`threads`)** | 0.6023 s | **0.1542 s** | **3.91x** | **97.7%** |
| **Clustering Logs (`processes`)** | 2.6121 s | **1.8000 s** | **1.45x** | **36.3%** |

---

## 4. Guide d'Exécution

```bash
# Démonstration complète avec benchmarks
python run_project.py

# Exécution des tests unitaires
python tests/run_tests.py

# Démos ciblées
python run_project.py agent       # Démo des 4 agents asynchrones
python run_project.py process     # Démo calcul CPU multiprocessus
python run_project.py thread      # Démo requêtes télémétriques multithread
python run_project.py broker      # Démo Dead Letter Queue (DLQ)
```
