"""CloudSentinel: Full-Featured CRUD Microservice with MongoDB & Embedded Frontend."""

import os
import re
import sys
import time
import json
import logging
import threading
from datetime import datetime
from flask import Flask, jsonify, request, render_template_string
from bson import ObjectId

# Ensure CloudSentinel root is in path for agent triage
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

app = Flask(__name__)

# Configure logging to disk
log_dir = os.path.join(os.path.dirname(__file__), "logs")
os.makedirs(log_dir, exist_ok=True)
log_file = os.path.join(log_dir, "app.log")

logging.basicConfig(
    filename=log_file,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(threadName)s] %(message)s"
)

# -------------------------------------------------------------
# MongoDB Initialization with Automatic In-Memory Fallback
# -------------------------------------------------------------
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
mongo_connected = False
db = None
orders_collection = None

# Fallback in-memory store in case MongoDB is not running locally
in_memory_orders = []
order_counter = 1

try:
    from pymongo import MongoClient
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=1200)
    # Check if MongoDB is actually reachable
    client.server_info()
    db = client["cloudsentinel_db"]
    orders_collection = db["orders"]
    mongo_connected = True
    logging.info(f"Connected to MongoDB at {MONGO_URI}")
except Exception as e:
    mongo_connected = False
    logging.warning(f"MongoDB not reachable ({e}). Using in-memory fallback store.")

# Pre-populate sample orders if empty
def init_sample_data():
    global order_counter
    sample_orders = [
        {"customer": "Eya Houri", "item": "Cloud Compute Node A1", "quantity": 2, "amount": 199.50, "status": "COMPLETED"},
        {"customer": "Youssef Ben Romdhane", "item": "Vector Database License", "quantity": 1, "amount": 450.00, "status": "COMPLETED"},
        {"customer": "Jasser Ben Jomaa", "item": "CloudSentinel SRE Gateway", "quantity": 3, "amount": 890.00, "status": "PENDING"}
    ]
    if mongo_connected and orders_collection is not None:
        if orders_collection.count_documents({}) == 0:
            for o in sample_orders:
                o["created_at"] = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
                orders_collection.insert_one(o)
    else:
        if not in_memory_orders:
            for o in sample_orders:
                o["_id"] = str(order_counter)
                order_counter += 1
                o["created_at"] = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
                in_memory_orders.append(o)

init_sample_data()

# -------------------------------------------------------------
# Concurrency & Crash Simulation State
# -------------------------------------------------------------
lock = threading.Lock()
active_connections = 0
MAX_CONNECTIONS = 15
leaked_memory = []
service_down = False
crash_reason = ""

# -------------------------------------------------------------
# HTML Frontend Template (Modern Tailwind CSS Dashboard)
# -------------------------------------------------------------
FRONTEND_HTML = """<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CloudSentinel — CRUD Orders & Payments Microservice</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Inter', sans-serif; }
        .font-mono { font-family: 'JetBrains Mono', monospace; }
        .pulse-crash { animation: crashBlink 0.8s infinite alternate; }
        @keyframes crashBlink { from { opacity: 1; } to { opacity: 0.3; } }
    </style>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen p-4 md:p-8">
    <div class="max-w-6xl mx-auto space-y-6">

        <!-- Top Header & DB Connection Status -->
        <header class="flex flex-col md:flex-row justify-between items-start md:items-center pb-5 border-b border-slate-800 gap-4">
            <div>
                <div class="flex items-center gap-2">
                    <span class="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                        MICROSERVICE CRUD + MONGODB
                    </span>
                    <span class="text-xs text-slate-400">ISAMM — Dr. Ebdelli Mounira</span>
                </div>
                <h1 class="text-2xl font-bold text-white tracking-tight mt-1">
                    CloudSentinel Payment & Orders Service
                </h1>
                <p class="text-xs text-slate-400">Microservice de gestion des commandes et transactions avec persistance MongoDB</p>
            </div>

            <!-- Database connection badge -->
            <div class="flex items-center gap-3">
                <div id="dbBadge" class="flex items-center gap-2 px-3 py-1.5 rounded-lg border text-xs font-mono">
                    <span class="w-2 h-2 rounded-full {{ 'bg-emerald-400 animate-ping' if mongo_status else 'bg-amber-400' }}"></span>
                    <span>{{ 'MongoDB Connecté (localhost:27017)' if mongo_status else 'Mode Fallback (In-Memory)' }}</span>
                </div>
            </div>
        </header>

        <!-- Create Order Modal / Form -->
        <div class="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg space-y-4">
            <h2 class="text-sm font-bold uppercase tracking-wider text-slate-300 flex items-center gap-2">
                <span>➕</span> <span>Créer une Nouvelle Commande (Create)</span>
            </h2>
            <form id="orderForm" onsubmit="createOrder(event)" class="grid grid-cols-1 md:grid-cols-5 gap-3">
                <div>
                    <label class="block text-[11px] text-slate-400 font-mono mb-1">Client :</label>
                    <input type="text" id="custName" required placeholder="ex. Malek Hadj" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white focus:outline-none focus:ring-1 focus:ring-indigo-500">
                </div>
                <div>
                    <label class="block text-[11px] text-slate-400 font-mono mb-1">Article :</label>
                    <input type="text" id="itemName" required placeholder="ex. Redis Cache Node" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white focus:outline-none focus:ring-1 focus:ring-indigo-500">
                </div>
                <div>
                    <label class="block text-[11px] text-slate-400 font-mono mb-1">Quantité :</label>
                    <input type="number" id="itemQty" required min="1" value="1" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white focus:outline-none focus:ring-1 focus:ring-indigo-500">
                </div>
                <div>
                    <label class="block text-[11px] text-slate-400 font-mono mb-1">Montant ($) :</label>
                    <input type="number" id="itemAmt" required min="0.01" step="0.01" value="99.95" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white focus:outline-none focus:ring-1 focus:ring-indigo-500">
                </div>
                <div class="flex items-end">
                    <button type="submit" class="w-full bg-emerald-600 hover:bg-emerald-500 text-white font-bold py-1.5 px-4 rounded-lg text-xs transition shadow flex items-center justify-center gap-1.5">
                        <span>✓</span> <span>Enregistrer</span>
                    </button>
                </div>
            </form>
        </div>

        <!-- Orders Table (Read, Update, Delete) -->
        <div class="bg-slate-900 border border-slate-800 rounded-xl shadow-lg overflow-hidden">
            <div class="p-4 border-b border-slate-800 flex items-center justify-between">
                <h2 class="text-sm font-bold uppercase tracking-wider text-slate-300 flex items-center gap-2">
                    <span>📦</span> <span>Commandes Enregistrées (Read / Update / Delete)</span>
                </h2>
                <button onclick="loadOrders()" class="text-xs font-mono text-indigo-400 hover:text-indigo-300">↻ Rafraîchir</button>
            </div>
            <div class="overflow-x-auto">
                <table class="w-full text-left text-xs">
                    <thead class="bg-slate-950 text-slate-400 font-mono border-b border-slate-800">
                        <tr>
                            <th class="p-3">ID</th>
                            <th class="p-3">Client</th>
                            <th class="p-3">Article</th>
                            <th class="p-3">Quantité</th>
                            <th class="p-3">Montant</th>
                            <th class="p-3">Date</th>
                            <th class="p-3">Statut</th>
                            <th class="p-3 text-right">Actions</th>
                        </tr>
                    </thead>
                    <tbody id="ordersTableBody" class="divide-y divide-slate-800/60 font-mono">
                        <tr><td colspan="8" class="p-4 text-center text-slate-500">Chargement des commandes...</td></tr>
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Live Agent Triage Results Card -->
        <div id="triageResultBox" class="hidden bg-slate-900 border-2 border-indigo-500/60 rounded-xl p-5 space-y-4 shadow-2xl">
            <div class="flex items-center justify-between pb-3 border-b border-slate-800">
                <div class="flex items-center gap-2">
                    <span class="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-ping"></span>
                    <h3 class="font-bold text-white text-sm">Résultat du Triage Multi-Agents (Gemini Flash)</h3>
                </div>
                <span id="triageTimer" class="text-xs font-mono text-emerald-400">Diagnostic en 0.00s</span>
            </div>
            <div id="triageReport" class="text-xs text-slate-200 font-mono whitespace-pre-wrap leading-relaxed bg-slate-950 p-4 rounded-lg border border-slate-800 max-h-72 overflow-y-auto">
            </div>
        </div>

    </div>

    <script>
        async function loadOrders() {
            try {
                const res = await fetch('/api/orders');
                const orders = await res.json();
                const tbody = document.getElementById('ordersTableBody');
                if (orders.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="8" class="p-4 text-center text-slate-500">Aucune commande enregistrée.</td></tr>';
                    return;
                }
                tbody.innerHTML = orders.map(o => `
                    <tr class="hover:bg-slate-800/30 transition">
                        <td class="p-3 text-slate-400 text-[10px]">${o._id.substring(0,8)}...</td>
                        <td class="p-3 text-white font-medium">${o.customer}</td>
                        <td class="p-3 text-slate-300">${o.item}</td>
                        <td class="p-3 text-slate-400">${o.quantity}</td>
                        <td class="p-3 text-emerald-400 font-bold">$${o.amount.toFixed(2)}</td>
                        <td class="p-3 text-slate-400 text-[10px]">${o.created_at || '—'}</td>
                        <td class="p-3">
                            <span class="px-2 py-0.5 rounded text-[10px] font-bold ${
                                o.status === 'COMPLETED' ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' :
                                o.status === 'PENDING' ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20' :
                                'bg-rose-500/10 text-rose-400 border border-rose-500/20'
                            }">${o.status}</span>
                        </td>
                        <td class="p-3 text-right space-x-1">
                            <button onclick="toggleStatus('${o._id}', '${o.status}')" class="bg-indigo-600/30 hover:bg-indigo-600/50 text-indigo-300 px-2 py-0.5 rounded text-[10px]">Changer Statut</button>
                            <button onclick="deleteOrder('${o._id}')" class="bg-rose-600/30 hover:bg-rose-600/50 text-rose-300 px-2 py-0.5 rounded text-[10px]">Supprimer</button>
                        </td>
                    </tr>
                `).join('');
            } catch (err) {
                console.error(err);
            }
        }

        async function createOrder(e) {
            e.preventDefault();
            const data = {
                customer: document.getElementById('custName').value,
                item: document.getElementById('itemName').value,
                quantity: parseInt(document.getElementById('itemQty').value),
                amount: parseFloat(document.getElementById('itemAmt').value),
                status: 'PENDING'
            };
            const res = await fetch('/api/orders', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(data)
            });
            if (res.ok) {
                document.getElementById('orderForm').reset();
                loadOrders();
            } else {
                alert('Erreur lors de la création');
            }
        }

        async function toggleStatus(id, currentStatus) {
            const next = currentStatus === 'PENDING' ? 'COMPLETED' : 'PENDING';
            await fetch(`/api/orders/${id}`, {
                method: 'PUT',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({status: next})
            });
            loadOrders();
        }

        async function deleteOrder(id) {
            if (confirm('Voulez-vous supprimer cette commande ?')) {
                await fetch(`/api/orders/${id}`, { method: 'DELETE' });
                loadOrders();
            }
        }

        // Auto load on start
        loadOrders();
    </script>
</body>
</html>
"""

# -------------------------------------------------------------
# Crash State Guard (keeps service down once overwhelmed)
# -------------------------------------------------------------
@app.before_request
def check_service_health():
    if service_down:
        if request.path.startswith("/api/"):
            return jsonify({"error": "ServiceUnavailable", "message": crash_reason}), 500
        return (
            "<html><body style='background:#0f172a;color:#f87171;font-family:monospace;padding:40px;'>"
            "<h1>503 Service Unavailable</h1>"
            "<p><strong>CloudSentinel Microservice has crashed under load.</strong></p>"
            f"<pre style='background:#1e293b;padding:16px;border-radius:8px;color:#fca5a5;'>{crash_reason}</pre>"
            "<p style='color:#94a3b8;'>Restart <code>python app.py</code> to recover the service.</p>"
            "</body></html>",
            503,
        )


# -------------------------------------------------------------
# Defensive WAF Monitor (logs suspicious patterns to app.log)
# -------------------------------------------------------------
WAF_RULES = [
    ("SQLI_SIGNATURE", re.compile(r"(?i)(\bunion\s+select\b|\bor\s+['\"]?1['\"]?\s*=\s*['\"]?1|\bsleep\s*\(|\bwaitfor\s+delay\b|--\s*$)")),
    ("NOSQL_OPERATOR", re.compile(r"(?i)(\$where|\$ne|\$gt|\$lt|\$regex|\$nin)")),
    ("XSS_SIGNATURE", re.compile(r"(?i)(<script\b|javascript:|onerror\s*=|onload\s*=)")),
]


@app.before_request
def waf_inspect_request():
    """Inspect incoming query/body for common injection patterns and log WAF alerts."""
    from urllib.parse import unquote_plus
    raw_query = unquote_plus(request.query_string.decode("utf-8", errors="ignore"))
    raw_body = request.get_data(as_text=True) or ""
    payload_text = f"{request.path} {raw_query} {raw_body}"

    for rule_name, pattern in WAF_RULES:
        if pattern.search(payload_text):
            logging.warning(
                f"[WAF-ALERT] Blocked {rule_name} | IP={request.remote_addr} "
                f"| {request.method} {request.full_path.rstrip('?')}"
            )
            return jsonify({
                "error": "Forbidden",
                "waf_rule": rule_name,
                "message": "Request blocked by CloudSentinel WAF."
            }), 403


# -------------------------------------------------------------
# REST API Endpoints (CRUD)
# -------------------------------------------------------------

@app.route("/", methods=["GET"])
def index():
    return render_template_string(
        FRONTEND_HTML,
        mongo_status=mongo_connected
    )


# 1. READ ALL (GET)
@app.route("/api/orders", methods=["GET"])
def get_orders():
    if mongo_connected and orders_collection is not None:
        docs = list(orders_collection.find().sort("_id", -1))
        for d in docs:
            d["_id"] = str(d["_id"])
        return jsonify(docs), 200
    else:
        return jsonify(list(reversed(in_memory_orders))), 200


# 2. CREATE (POST)
@app.route("/api/orders", methods=["POST"])
def create_order():
    global order_counter
    data = request.get_json() or {}
    customer = data.get("customer", "Anonymous")
    item = data.get("item", "Service Item")
    quantity = int(data.get("quantity", 1))
    amount = float(data.get("amount", 0.0))
    status = data.get("status", "PENDING")

    new_order = {
        "customer": customer,
        "item": item,
        "quantity": quantity,
        "amount": amount,
        "status": status,
        "created_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    }

    if mongo_connected and orders_collection is not None:
        result = orders_collection.insert_one(new_order)
        new_order["_id"] = str(result.inserted_id)
    else:
        new_order["_id"] = str(order_counter)
        order_counter += 1
        in_memory_orders.append(new_order)

    logging.info(f"Order created: {new_order['_id']} for {customer} (${amount})")
    return jsonify(new_order), 201


# 3. UPDATE (PUT)
@app.route("/api/orders/<order_id>", methods=["PUT"])
def update_order(order_id):
    raw_data = request.get_json() or {}
    allowed_fields = {"customer", "item", "quantity", "amount", "status"}
    data = {k: v for k, v in raw_data.items() if k in allowed_fields}
    if not data:
        return jsonify({"error": "No valid fields provided"}), 400
    if mongo_connected and orders_collection is not None:
        try:
            query = {"_id": ObjectId(order_id)}
        except Exception:
            query = {"_id": order_id}
        orders_collection.update_one(query, {"$set": data})
        logging.info(f"Order {order_id} updated: {data}")
        return jsonify({"message": "Updated successfully"}), 200
    else:
        for o in in_memory_orders:
            if o["_id"] == order_id:
                o.update(data)
                logging.info(f"Order {order_id} updated: {data}")
                return jsonify({"message": "Updated successfully"}), 200
        return jsonify({"error": "Not found"}), 404


# 4. DELETE (DELETE)
@app.route("/api/orders/<order_id>", methods=["DELETE"])
def delete_order(order_id):
    if mongo_connected and orders_collection is not None:
        try:
            query = {"_id": ObjectId(order_id)}
        except Exception:
            query = {"_id": order_id}
        orders_collection.delete_one(query)
        logging.info(f"Order {order_id} deleted")
        return jsonify({"message": "Deleted successfully"}), 200
    else:
        global in_memory_orders
        in_memory_orders = [o for o in in_memory_orders if o["_id"] != order_id]
        logging.info(f"Order {order_id} deleted")
        return jsonify({"message": "Deleted successfully"}), 200


# -------------------------------------------------------------
# Checkout Endpoint & Crash / Stress Simulation
# -------------------------------------------------------------
@app.route("/api/checkout", methods=["POST", "GET"])
def checkout():
    global active_connections, leaked_memory, service_down, crash_reason
    with lock:
        active_connections += 1
        leaked_memory.append(b"M" * (1024 * 512))

    logging.info(f"Incoming checkout request | Active connections: {active_connections}/{MAX_CONNECTIONS}")

    try:
        if active_connections > MAX_CONNECTIONS:
            error_msg = (
                f"CRITICAL: ConnectionPoolTimeout: Exceeded limit of {MAX_CONNECTIONS} connections. "
                f"Current active: {active_connections}. 85 waiting threads blocked. "
                f"Container memory saturated (Heap: 98.2%). Pod OOMKilled risk."
            )
            with lock:
                service_down = True
                crash_reason = error_msg
            logging.error(f"HTTP 500 INTERNAL SERVER ERROR - {error_msg}")
            time.sleep(0.4)
            return jsonify({"error": "InternalServerError", "message": error_msg}), 500

        time.sleep(0.08)
        return jsonify({"status": "APPROVED", "active": active_connections}), 200
    finally:
        with lock:
            active_connections = max(0, active_connections - 1)


@app.route("/api/simulate-stress", methods=["POST"])
def simulate_stress():
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor

    target_url = "http://127.0.0.1:5000/api/checkout"
    results = []

    def _call(i):
        try:
            req = urllib.request.Request(target_url, data=b'{"amt":10}', headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                return resp.status
        except Exception as e:
            return 500

    with ThreadPoolExecutor(max_workers=30) as ex:
        futures = [ex.submit(_call, i) for i in range(60)]
        for f in futures:
            results.append(f.result())

    success = sum(1 for s in results if s == 200)
    crashed = sum(1 for s in results if s == 500)
    return jsonify({"total": len(results), "success": success, "crashed": crashed})


@app.route("/api/triage-crash", methods=["POST"])
def triage_crash():
    import asyncio
    from agents.specialists import (
        InfrastructureMetricsSpecialist,
        LogTraceSpecialist,
        SecurityDDoSSpecialist,
        GitDeploymentSpecialist
    )
    from concurrency.async_orchestrator import AsyncAgentOrchestrator

    with open(log_file, "r", encoding="utf-8") as f:
        lines = f.readlines()[-20:]
        logs_str = "".join(lines)

    task = (
        f"Production Flask microservice with MongoDB crashed under concurrent load. "
        f"Real log extract:\n{logs_str}\n"
        f"Investigate the incident, analyze connection pool saturation, and recommend remediation."
    )

    specialists = [
        InfrastructureMetricsSpecialist(use_gemini=True),
        LogTraceSpecialist(use_gemini=True),
        SecurityDDoSSpecialist(use_gemini=True),
        GitDeploymentSpecialist(use_gemini=True)
    ]
    orchestrator = AsyncAgentOrchestrator(specialists)

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    _, synthesis, _ = loop.run_until_complete(orchestrator.execute_concurrent(task))
    loop.close()

    return jsonify({"report": synthesis["report"]})


if __name__ == "__main__":
    print("=" * 70)
    print("  CLOUDSENTINEL CRUD APP + MONGODB + EMBEDDED FRONTEND")
    print("  Access Web Dashboard at : http://127.0.0.1:5000")
    print(f"  MongoDB Status          : {'CONNECTED' if mongo_connected else 'IN-MEMORY FALLBACK'}")
    print("=" * 70)
    app.run(host="0.0.0.0", port=5000, threaded=True)
