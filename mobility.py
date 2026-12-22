"""EthioMove planning, simulated capacity, analytics and optional Gemini AI helpers."""
from collections import defaultdict
import heapq
import json
import os
import urllib.request
import urllib.parse
from itertools import count

class JourneyEngine:
    """Finds direct and one/two-transfer journeys from the local route database."""
    def __init__(self, db):
        self.db = db

    def search(self, origin, destination, max_transfers=2):
        if not origin or not destination or origin == destination:
            return []
        graph = defaultdict(list)
        for route in self.db.get_routes():
            stops = route["stops"]
            for i, start in enumerate(stops):
                for j in range(i + 1, len(stops)):
                    end = stops[j]
                    span = j - i
                    total = max(1, len(stops) - 1)
                    graph[start].append({
                        "to": end, "route": route,
                        "minutes": max(1, round(route["minutes"] * span / total)),
                        "fare": round(route["fare"] * span / total, 2),
                        "wait": route["wait"] if i == 0 else 3,
                        "capacity": route["capacity"],
                        "stops": stops[i:j + 1],
                    })
        serial = count()
        queue = [(0, 0.0, 0.0, next(serial), origin, [], [origin], set())]
        found = []
        while queue:
            minutes, fare, wait, _, stop, legs, visited, used = heapq.heappop(queue)
            if stop == destination and legs:
                found.append({"minutes": minutes, "fare": fare, "wait": wait,
                              "legs": legs, "transfers": max(0, len(legs)-1),
                              "stops": visited})
                if len(found) >= 12:
                    break
                continue
            if len(legs) > max_transfers:
                continue
            for edge in graph.get(stop, []):
                nxt = edge["to"]
                rid = edge["route"]["id"]
                if nxt in visited or rid in used:
                    continue
                leg = {"route": edge["route"]["name"], "from": stop, "to": nxt,
                       "minutes": edge["minutes"], "fare": edge["fare"],
                       "wait": edge["wait"], "capacity": edge["capacity"],
                       "stops": edge["stops"]}
                heapq.heappush(queue, (minutes + edge["minutes"] + edge["wait"],
                    fare + edge["fare"], wait + edge["wait"], next(serial), nxt, legs + [leg],
                    visited + [nxt], used | {rid}))
        unique = {}
        for item in found:
            key = tuple((x["route"], x["from"], x["to"]) for x in item["legs"])
            unique[key] = item
        return sorted(unique.values(), key=lambda x: (x["minutes"], x["fare"], x["transfers"]))

class CapacityDemo:
    """Clearly simulated passenger occupancy; not sensor-derived."""
    LEVELS = ("Low", "Moderate", "Busy")
    def __init__(self, vehicles):
        self.vehicles = vehicles
        for i, v in enumerate(self.vehicles):
            v.setdefault("occupancy", (28, 56, 82)[i % 3])
            v.setdefault("capacity_level", self.level(v["occupancy"]))
    @staticmethod
    def level(value):
        return "Low" if value < 40 else ("Moderate" if value < 75 else "Busy")
    def advance(self):
        for i, v in enumerate(self.vehicles):
            value = v["occupancy"] + ((1 if int(v["position"] * 1000) % 2 else -1) * (1 + i))
            v["occupancy"] = max(8, min(96, value))
            v["capacity_level"] = self.level(v["occupancy"])

class Analytics:
    def __init__(self, db):
        self.db = db
    def snapshot(self, vehicles):
        routes = self.db.get_routes()
        levels = {x: sum(1 for v in vehicles if v.get("capacity_level") == x)
                  for x in CapacityDemo.LEVELS}
        return {"route_count": len(routes), "stop_count": len(self.db.get_stops()),
                "vehicle_count": len(vehicles), "average_fare":
                    round(sum(r["fare"] for r in routes) / len(routes), 2) if routes else 0,
                "capacity_levels": levels,
                "routes": sorted(routes, key=lambda r: r["minutes"]),
                "busy_routes": sorted(routes, key=lambda r: (r["capacity"] != "Busy", -r["minutes"]))}

class Assistant:
    """Optional Google Gemini API assistant with a safe offline fallback."""
    def __init__(self, db):
        self.db = db

    def answer_offline(self, question):
        q = question.casefold()
        routes = self.db.get_routes()
        if any(k in q for k in ("fare", "price", "cost")):
            return "Illustrative fares (ETB):\\n" + "\\n".join(
                f'{r["name"]}: {r["fare"]:.2f}' for r in routes)
        if any(k in q for k in ("busy", "crowd", "capacity", "seat")):
            return "Passenger levels shown in Fleet are simulated examples, not live passenger counts. Busy means the demo occupancy estimate is 75% or higher."
        if "stop" in q:
            return "Current database stops: " + ", ".join(self.db.get_stops())
        return "I can explain routes, transfers, fares, stops and simulated passenger levels. Ask me about a journey or a route."

    def answer_api(self, question):
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            return None
        model = os.environ.get("ETHIOMOVE_GEMINI_MODEL", "gemini-2.5-flash")
        endpoint = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            + urllib.parse.quote(model, safe="")
            + ":generateContent?key=" + urllib.parse.quote(key, safe="")
        )
        context = {
            "routes": self.db.get_routes(),
            "stops": self.db.get_stops(),
        }
        prompt = (
            "You are EthioMove, an assistant for a student public-transport prototype. "
            "Answer clearly and use only the local data supplied below. "
            "Never claim that vehicle locations, traffic, fares, passenger levels or arrival times are live. "
            "If information is missing, say so rather than inventing it. "
            "Clearly identify simulated vehicle information.\\n\\n"
            "LOCAL ETHIOMOVE DATA:\\n" + json.dumps(context, ensure_ascii=False) +
            "\\n\\nUSER QUESTION:\\n" + question
        )
        payload = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 700},
        }
        req = urllib.request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                result = json.loads(response.read().decode("utf-8"))
            parts = result.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            answer = "\\n".join(p.get("text", "") for p in parts if p.get("text"))
            return answer.strip() or None
        except Exception:
            return None
