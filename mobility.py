"""EthioMove planning, simulated capacity and analytics."""
from collections import defaultdict
import heapq
from itertools import count

class JourneyEngine:
    """Bounded best-first journey search without building a quadratic network graph."""
    RESULT_LIMIT = 20
    STATE_LIMIT = 12000

    def __init__(self, db):
        self.db = db
        self._route_signature = None
        self._routes_by_stop = {}

    def search(self, origin, destination, max_transfers=2):
        if not origin or not destination or origin == destination:
            return []

        # Do not decode map geometry for a journey search. Index each route by
        # the stops it serves, then expand only from the stop currently searched.
        try:
            routes = self.db.get_routes(include_shapes=False)
        except TypeError:
            routes = self.db.get_routes()
        signature = tuple((route.get("id"), route.get("name"), tuple(route.get("stops") or []), route.get("minutes"), route.get("wait"), route.get("fare"), route.get("distance_km")) for route in routes)
        if signature != self._route_signature:
            routes_by_stop = defaultdict(list)
            for route in routes:
                stops = route.get("stops") or []
                for index, stop in enumerate(stops[:-1]):
                    routes_by_stop[stop].append((route, index))
            self._routes_by_stop = routes_by_stop
            self._route_signature = signature
        routes_by_stop = self._routes_by_stop

        serial = count()
        # Priority is elapsed time including waiting; fare and transfers break ties.
        queue = [(0, 0.0, 0, next(serial), origin, [], (origin,), frozenset())]
        found = {}
        expanded = 0
        max_legs = max(1, int(max_transfers) + 1)

        while queue and expanded < self.STATE_LIMIT:
            elapsed, fare_total, transfer_count, _, stop, legs, visited, used_routes = heapq.heappop(queue)
            expanded += 1

            if stop == destination and legs:
                key = tuple((leg["route"], leg["from"], leg["to"]) for leg in legs)
                found[key] = {
                    "minutes": elapsed, "fare": fare_total,
                    "wait": sum(leg["wait"] for leg in legs),
                    "legs": legs, "transfers": max(0, len(legs) - 1),
                    "stops": list(visited),
                }
                if len(found) >= self.RESULT_LIMIT:
                    best = sorted(found.values(), key=lambda x: (x["minutes"], x["fare"], x["transfers"]))
                    cutoff = best[self.RESULT_LIMIT - 1]["minutes"]
                    if not queue or queue[0][0] > cutoff:
                        break
                continue

            if len(legs) >= max_legs:
                continue

            for route, start_index in routes_by_stop.get(stop, ()):
                route_id = route.get("id")
                if route_id in used_routes:
                    continue
                stops = route.get("stops") or []
                total_segments = max(1, len(stops) - 1)
                for end_index in range(start_index + 1, len(stops)):
                    next_stop = stops[end_index]
                    if next_stop in visited:
                        continue
                    span = end_index - start_index
                    fraction = span / total_segments
                    leg_wait = float(route.get("wait", 0) if start_index == 0 else 3)
                    leg_minutes = max(1, round(float(route.get("minutes", 1)) * fraction))
                    leg_fare = round(float(route.get("fare", 0)) * fraction, 2)
                    leg = {
                        "route": route.get("name", ""),
                        "from": stop, "to": next_stop,
                        "minutes": leg_minutes, "fare": leg_fare,
                        "distance_km": round(float(route.get("distance_km", 0) or 0) * fraction, 2),
                        "wait": leg_wait, "capacity": route.get("capacity", "Unknown"),
                        "stops": stops[start_index:end_index + 1],
                    }
                    new_elapsed = elapsed + leg_minutes + leg_wait
                    heapq.heappush(queue, (
                        new_elapsed, fare_total + leg_fare, len(legs),
                        next(serial), next_stop, legs + [leg],
                        visited + tuple(stops[start_index + 1:end_index + 1]),
                        used_routes | {route_id},
                    ))

        ordered = sorted(found.values(), key=lambda x: (x["minutes"], x["fare"], x["transfers"]))
        return ordered[:self.RESULT_LIMIT]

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
