"""EthioMove web prototype backend. Shares the existing local SQLite database."""
import os
import time
import secrets
from functools import wraps
from flask import Flask, jsonify, request, session, send_from_directory
from database import TransportDB
from auth import verify, create_user, count_users

BASE = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder="web", static_url_path="/static")
secret = os.environ.get("ETHIOMOVE_SESSION_SECRET")
if not secret and os.environ.get("RENDER"):
    raise RuntimeError("Set ETHIOMOVE_SESSION_SECRET in Render environment variables.")
app.secret_key = secret or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=bool(os.environ.get("RENDER")))
db = TransportDB()

# Optional first-admin bootstrap. Set these Render environment variables once.
if count_users() == 0 and os.environ.get("ETHIOMOVE_ADMIN_USERNAME") and os.environ.get("ETHIOMOVE_ADMIN_PASSWORD"):
    create_user(os.environ["ETHIOMOVE_ADMIN_USERNAME"], os.environ["ETHIOMOVE_ADMIN_PASSWORD"],
                os.environ.get("ETHIOMOVE_ADMIN_NAME", "EthioMove Administrator"),
                os.environ.get("ETHIOMOVE_ADMIN_EMAIL", "admin@example.invalid"),
                os.environ.get("ETHIOMOVE_ADMIN_PHONE", "Not provided"), "admin")

# Manual starter network only. GTFS is intentionally disabled.
db.seed_manual_network(60)

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        user = session.get("user")
        if not user:
            return jsonify({"error": "Please sign in."}), 401
        if user.get("role") != "admin":
            return jsonify({"error": "Administrator access required."}), 403
        return fn(*args, **kwargs)
    return wrapped

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("user"):
            return jsonify({"error": "Please sign in."}), 401
        return fn(*args, **kwargs)
    return wrapped

@app.get("/")
def index():
    return send_from_directory(os.path.join(BASE, "web"), "index.html")

@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    user = verify(str(data.get("username", "")), str(data.get("password", "")))
    if not user:
        return jsonify({"error": "Incorrect username or password."}), 401
    session.clear()
    session["user"] = {k: user[k] for k in ("id", "username", "full_name", "role")}
    return jsonify({"user": session["user"]})

@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    try:
        create_user(str(data.get("username", "")), str(data.get("password", "")),
                    str(data.get("full_name", "")), str(data.get("email", "")),
                    str(data.get("phone", "")), "user")
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"ok": True}), 201

@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"ok": True})

@app.get("/api/me")
def me():
    return jsonify({"user": session.get("user")})

def get_network():
    routes = db.get_routes()
    stops = db.get_stops()
    return routes, stops

@app.get("/api/overview")
@login_required
def overview():
    routes, stops = get_network()
    return jsonify({
        "route_count": len(routes), "stop_count": len(stops),
        "vehicle_count": sum(2 for r in routes if r.get("source")) or len(db.get_vehicles()),
        "routes": routes[:8],
        "simulation": True
    })

@app.get("/api/routes")
@login_required
def routes_api():
    routes, _ = get_network()
    return jsonify(routes)

@app.post("/api/admin/routes")
@admin_required
def save_route_api():
    data = request.get_json(silent=True) or {}
    try:
        route_id = data.get("id")
        stops = data.get("stops") or []
        if isinstance(stops, str):
            stops = [s.strip() for s in stops.split(",") if s.strip()]
        db.save_route(int(route_id) if route_id else None, str(data.get("name", "")), stops,
                      int(data.get("minutes", 0)), int(data.get("wait", 0)),
                      str(data.get("capacity", "Not set")), float(data.get("fare", 0)))
        if route_id:
            with db.connect() as con:
                con.execute("UPDATE routes SET source='Manual entry' WHERE id=?", (int(route_id),))
        else:
            with db.connect() as con:
                con.execute("UPDATE routes SET source='Manual entry' WHERE id=(SELECT MAX(id) FROM routes)")
        return jsonify({"ok": True})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400

@app.delete("/api/admin/routes/<int:route_id>")
@admin_required
def delete_route_api(route_id):
    db.delete_route(route_id)
    return jsonify({"ok": True})

@app.get("/api/admin/buses-list")
@admin_required
def buses_list_api():
    return jsonify(db.get_vehicles())

@app.post("/api/admin/buses")
@admin_required
def save_bus_api():
    data = request.get_json(silent=True) or {}
    try:
        db.save_vehicle(data.get("old_name"), str(data.get("name", "")),
                        str(data.get("route", "")), str(data.get("status", "Active")))
        return jsonify({"ok": True})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400

@app.delete("/api/admin/buses/<path:name>")
@admin_required
def delete_bus_api(name):
    db.delete_vehicle(name)
    return jsonify({"ok": True})

@app.get("/api/stops")
@login_required
def stops_api():
    return jsonify(db.get_stops())

@app.get("/api/fleet")
@login_required
def fleet():
    routes = db.get_routes()
    vehicles = db.get_vehicles()
    now = int(time.time())
    output = []
    for i, vehicle in enumerate(vehicles):
        route = next((r for r in routes if r["name"] == vehicle["route"] or r.get("code") == vehicle["route"]), None)
        # Demo positions only: repeatable animation, not GPS.
        progress = ((now / 75.0 + i * 0.173) % 1.0)
        occupancy = 25 + ((now // 8 + i * 19) % 68)
        output.append({
            "name": vehicle["name"], "route": vehicle["route"],
            "status": "Simulated", "progress": round(progress, 3),
            "occupancy": occupancy,
            "capacity_level": "Low" if occupancy < 40 else ("Moderate" if occupancy < 75 else "Busy"),
            "shape": (route or {}).get("shape", [])
        })
    return jsonify(output)

@app.post("/api/plan")
@login_required
def plan():
    data = request.get_json(silent=True) or {}
    origin, destination = data.get("origin"), data.get("destination")
    if not origin or not destination or origin == destination:
        return jsonify({"error": "Choose two different stops."}), 400
    routes, _ = get_network()
    graph = {}
    for route in routes:
        stops = route["stops"]
        for i, start in enumerate(stops):
            for j in range(i + 1, len(stops)):
                end = stops[j]
                span = j - i
                total = max(1, len(stops) - 1)
                graph.setdefault(start, []).append({
                    "to": end, "route": route,
                    "minutes": max(1, round(route["minutes"] * span / total)),
                    "fare": round(route["fare"] * span / total, 2),
                    "wait": route["wait"] if i == 0 else 3,
                    "stops": stops[i:j + 1]
                })
    import heapq
    from itertools import count
    serial = count()
    queue = [(0, 0.0, next(serial), origin, [], [origin], frozenset())]
    found = []
    while queue and len(found) < 8:
        minutes, fare, _, stop, legs, visited, used = heapq.heappop(queue)
        if stop == destination and legs:
            found.append({"minutes": minutes, "fare": round(fare, 2),
                          "transfers": len(legs)-1, "legs": legs})
            continue
        if len(legs) >= 3:
            continue
        for edge in graph.get(stop, []):
            route_id = edge["route"]["id"]
            if edge["to"] in visited or route_id in used:
                continue
            leg = {"route": edge["route"]["name"], "from": stop, "to": edge["to"],
                   "minutes": edge["minutes"], "fare": edge["fare"],
                   "stops": edge["stops"]}
            heapq.heappush(queue, (minutes + edge["minutes"] + edge["wait"],
                fare + edge["fare"], next(serial), edge["to"], legs + [leg],
                visited + [edge["to"]], used | {route_id}))
    found.sort(key=lambda x: (x["minutes"], x["fare"], x["transfers"]))
    return jsonify(found)

@app.get("/api/analytics")
@login_required
def analytics():
    routes, stops = get_network()
    vehicles = db.get_vehicles()
    fares = [r["fare"] for r in routes]
    return jsonify({
        "routes": len(routes), "stops": len(stops), "vehicles": len(vehicles),
        "average_fare": round(sum(fares)/len(fares), 2) if fares else 0,
        "simulated": True
    })

@app.post("/api/assistant")
@login_required
def assistant():
    data = request.get_json(silent=True) or {}
    q = str(data.get("question", "")).lower()
    routes, stops = get_network()
    if any(word in q for word in ("fare", "price", "cost")):
        answer = "Illustrative fares (ETB): " + "; ".join(f'{r["name"]}: {r["fare"]:.2f}' for r in routes[:12])
    elif any(word in q for word in ("busy", "crowd", "capacity", "seat")):
        answer = "Passenger occupancy in this demo is simulated. It is not measured passenger data."
    elif "stop" in q:
        answer = "Stops in the current local database: " + ", ".join(stops[:40])
    elif "route" in q or "bus" in q:
        answer = f"The current database contains {len(routes)} bus route records. Open Routes to browse them."
    else:
        answer = "I can help with route information, stops, journey planning, illustrative fares and simulated passenger levels."
    return jsonify({"answer": answer})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)
