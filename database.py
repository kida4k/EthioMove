"""SQLite storage for the EthioMove school-project prototype."""
import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("ethiomove.db")

SEED_STOPS = ["Bole", "Megenagna", "Piassa", "Mexico", "Merkato"]
SEED_ROUTES = [
    ("Bole – Piassa", ["Bole", "Megenagna", "Piassa"], 35, 8, "Moderate", 25),
    ("Bole – Merkato", ["Bole", "Mexico", "Merkato"], 40, 6, "Busy", 30),
    ("Megenagna – Merkato", ["Megenagna", "Piassa", "Mexico", "Merkato"], 32, 10, "Available", 22),
    ("Piassa – Mexico", ["Piassa", "Mexico"], 18, 5, "Moderate", 15),
]

class TransportDB:
    def __init__(self, path=DB_PATH):
        self.path = str(path)
        self.initialize()

    def connect(self):
        return sqlite3.connect(self.path)

    def initialize(self):
        with self.connect() as con:
            con.execute("""CREATE TABLE IF NOT EXISTS stops (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                latitude REAL, longitude REAL
            )""")
            con.execute("""CREATE TABLE IF NOT EXISTS routes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                stops_json TEXT NOT NULL,
                minutes INTEGER NOT NULL,
                wait_minutes INTEGER NOT NULL,
                capacity TEXT NOT NULL,
                fare REAL NOT NULL DEFAULT 0,
                route_code TEXT, distance_km REAL NOT NULL DEFAULT 0, source TEXT, shape_json TEXT
            )""")
            con.execute("""CREATE TABLE IF NOT EXISTS vehicles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                route_name TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Simulated'
            )""")
            stop_cols = {row[1] for row in con.execute("PRAGMA table_info(stops)")}
            for col, typ in (("latitude", "REAL"), ("longitude", "REAL"), ("gtfs_stop_id", "TEXT")):
                if col not in stop_cols: con.execute("ALTER TABLE stops ADD COLUMN " + col + " " + typ)
            route_cols = {row[1] for row in con.execute("PRAGMA table_info(routes)")}
            for col, typ in (("route_code", "TEXT"), ("distance_km", "REAL NOT NULL DEFAULT 0"), ("source", "TEXT"), ("shape_json", "TEXT")):
                if col not in route_cols: con.execute("ALTER TABLE routes ADD COLUMN " + col + " " + typ)
            # Upgrade older generated labels to the official GTFS route code + vehicle suffix.
            con.execute("""UPDATE vehicles
                SET name = route_name || '-' || substr(name, -2)
                WHERE name LIKE 'Bus %' AND route_name <> ''""")
            if con.execute("SELECT COUNT(*) FROM stops").fetchone()[0] == 0:
                con.executemany("INSERT INTO stops(name) VALUES(?)", [(s,) for s in SEED_STOPS])
            if con.execute("SELECT COUNT(*) FROM routes").fetchone()[0] == 0:
                con.executemany(
                    "INSERT INTO routes(name,stops_json,minutes,wait_minutes,capacity,fare) VALUES(?,?,?,?,?,?)",
                    [(n, json.dumps(s), m, w, c, f) for n,s,m,w,c,f in SEED_ROUTES]
                )
            # Existing vehicles remain active by default; only an explicit admin action disables one.
            con.execute("UPDATE vehicles SET status='Active' WHERE status IS NULL OR status='' OR status='Simulated'")
            if con.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 0:
                con.executemany("INSERT INTO vehicles(name,route_name,status) VALUES(?,?,?)",
                    [("Demo 01", "Bole – Piassa", "Active"),
                     ("Demo 02", "Bole – Merkato", "Active"),
                     ("Demo 03", "Megenagna – Merkato", "Active")])

    def get_stops(self):
        with self.connect() as con:
            return [r[0] for r in con.execute("SELECT name FROM stops ORDER BY name")]

    def add_stop(self, name):
        name = name.strip()
        if not name:
            raise ValueError("Enter a stop name.")
        with self.connect() as con:
            con.execute("INSERT INTO stops(name) VALUES(?)", (name,))

    def delete_stop(self, name):
        with self.connect() as con:
            used = con.execute("SELECT COUNT(*) FROM routes WHERE stops_json LIKE ?",
                               ('%"' + name.replace('"', '') + '"%',)).fetchone()[0]
            if used:
                raise ValueError("This stop is used by a route. Edit or remove that route first.")
            con.execute("DELETE FROM stops WHERE name=?", (name,))

    def get_routes(self, include_shapes=True):
        shape_column = ",shape_json" if include_shapes else ""
        with self.connect() as con:
            rows = con.execute(
                "SELECT id,name,stops_json,minutes,wait_minutes,capacity,fare,route_code,distance_km,source" +
                shape_column + " FROM routes ORDER BY name"
            ).fetchall()
        routes = []
        for row in rows:
            item = {"id":row[0], "name":row[1], "stops":json.loads(row[2]), "minutes":row[3],
                    "wait":row[4], "capacity":row[5], "fare":row[6], "code":row[7] or "",
                    "distance_km":row[8] or 0, "source":row[9] or ""}
            if include_shapes:
                item["shape"] = json.loads(row[10]) if row[10] else []
            routes.append(item)
        return routes

    def get_route_shape(self, route_id):
        """Fetch one route geometry only when the map is ready to draw it."""
        with self.connect() as con:
            row = con.execute("SELECT shape_json FROM routes WHERE id=?", (route_id,)).fetchone()
        return json.loads(row[0]) if row and row[0] else []

    def sync_simulated_bus_fleet(self):
        """Maintain exactly 60 simulated buses, weighted toward longer routes."""
        target = 60
        routes = self.get_routes(include_shapes=False)
        if not routes:
            with self.connect() as con:
                con.execute("DELETE FROM vehicles")
            return 0

        # Keep every route represented when there are at most 60 directions.
        # Allocate remaining buses by a stable weight using route distance and stop count.
        ordered = sorted(routes, key=lambda r: (str(r.get("code") or "").casefold(),
                                                str(r.get("name") or "").casefold(),
                                                int(r.get("id") or 0)))
        weights = {}
        for route in ordered:
            distance = max(0.0, float(route.get("distance_km") or 0))
            stop_count = max(2, len(route.get("stops") or []))
            weights[route["id"]] = max(1.0, distance, stop_count * 1.5)

        allocation = {route["id"]: 0 for route in ordered}
        if len(ordered) >= target:
            # If the feed has more route directions than buses, select 60
            # directions with the strongest coverage weight; all route records remain.
            selected = sorted(ordered, key=lambda r: (-weights[r["id"]], str(r.get("name") or "")))[:target]
            for route in selected:
                allocation[route["id"]] = 1
        else:
            for route in ordered:
                allocation[route["id"]] = 1
            remaining = target - len(ordered)
            for _ in range(remaining):
                route = max(ordered, key=lambda r: (
                    weights[r["id"]] / (allocation[r["id"]] + 1),
                    -int(r.get("id") or 0)))
                allocation[route["id"]] += 1

        with self.connect() as con:
            existing = {row[0]: row[1] for row in
                        con.execute("SELECT name,status FROM vehicles").fetchall()}
            desired = {}
            for route in ordered:
                for number in range(1, allocation[route["id"]] + 1):
                    code = route.get("code") or str(route.get("id"))
                    name = "{}-{}-{:02d}".format(code, route["id"], number)
                    desired[name] = route["name"]
            con.execute("DELETE FROM vehicles")
            con.executemany(
                "INSERT INTO vehicles(name,route_name,status) VALUES(?,?,?)",
                [(name, route_name, existing.get(name, "Active"))
                 for name, route_name in desired.items()]
            )
        return len(desired)

    def save_route(self, route_id, name, stops, minutes, wait, capacity, fare):
        name = name.strip()
        if not name or len(stops) < 2:
            raise ValueError("A route needs a name and at least two stops.")
        if len(set(stops)) != len(stops):
            raise ValueError("A route cannot repeat a stop.")
        if minutes <= 0 or wait < 0 or fare < 0:
            raise ValueError("Journey time must be positive; wait and fare cannot be negative.")
        with self.connect() as con:
            values = (name, json.dumps(stops, ensure_ascii=False), minutes, wait, capacity, fare)
            if route_id:
                con.execute("UPDATE routes SET name=?,stops_json=?,minutes=?,wait_minutes=?,capacity=?,fare=? WHERE id=?",
                            values + (route_id,))
            else:
                con.execute("INSERT INTO routes(name,stops_json,minutes,wait_minutes,capacity,fare) VALUES(?,?,?,?,?,?)", values)

    def delete_route(self, route_id):
        with self.connect() as con:
            con.execute("DELETE FROM routes WHERE id=?", (route_id,))

    def get_vehicles(self):
        with self.connect() as con:
            return [{"name":r[0], "route":r[1], "status":r[2]}
                    for r in con.execute("SELECT name,route_name,status FROM vehicles ORDER BY name")]

    def save_vehicle(self, old_name, name, route_name, status="Simulated"):
        name=name.strip()
        if not name or not route_name:
            raise ValueError("Vehicle name and route are required.")
        with self.connect() as con:
            if old_name:
                con.execute("UPDATE vehicles SET name=?,route_name=?,status=? WHERE name=?",
                            (name,route_name,status,old_name))
            else:
                con.execute("INSERT INTO vehicles(name,route_name,status) VALUES(?,?,?)",
                            (name,route_name,status))

    def delete_vehicle(self, name):
        with self.connect() as con:
            con.execute("DELETE FROM vehicles WHERE name=?", (name,))

    def set_vehicle_active(self, name, active):
        """Persist an administrator's activation choice for a vehicle."""
        with self.connect() as con:
            cur = con.execute("UPDATE vehicles SET status=? WHERE name=?",
                              ("Active" if active else "Inactive", name))
            if cur.rowcount == 0:
                raise ValueError("Vehicle was not found.")

    def replace_gtfs_network(self, records, stop_details=None):
        """Replace the imported GTFS network, including estimated fares and stop coordinates."""
        stop_details = stop_details or []
        details = {(s.get("name") or "").casefold(): s for s in stop_details if s.get("name")}
        with self.connect() as con:
            con.execute("DELETE FROM vehicles")
            con.execute("DELETE FROM routes")
            con.execute("DELETE FROM stops")
            # Keep all GTFS stops, even if they are not present in selected route directions.
            for detail in stop_details:
                name=(detail.get("name") or "").strip()
                if not name: continue
                con.execute("INSERT OR IGNORE INTO stops(name,latitude,longitude,gtfs_stop_id) VALUES(?,?,?,?)",
                    (name,detail.get("latitude"),detail.get("longitude"),detail.get("id")))
            seen = set()
            for r in records:
                for name in r["stops"]:
                    key = name.casefold()
                    if key in seen: continue
                    seen.add(key)
                    detail = details.get(key, {})
                    con.execute(
                        "INSERT OR IGNORE INTO stops(name,latitude,longitude,gtfs_stop_id) VALUES(?,?,?,?)",
                        (name, detail.get("latitude"), detail.get("longitude"), detail.get("id"))
                    )
                con.execute(
                    """INSERT INTO routes(name,stops_json,minutes,wait_minutes,capacity,fare,route_code,distance_km,source,shape_json)
                       VALUES(?,?,?,?,?,?,?,?,?,?)""",
                    (r["name"], json.dumps(r["stops"], ensure_ascii=False),
                     max(5, int(r.get("minutes") or round(r["distance_km"]*3))), 5, "Unverified",
                     float(r.get("fare", 0)), r["code"], r["distance_km"], r["source"],
                     json.dumps(r.get("shape", [])))
                )
"""SQLite storage for the EthioMove school-project prototype."""
import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("ethiomove.db")

SEED_STOPS = ["Bole", "Megenagna", "Piassa", "Mexico", "Merkato"]
SEED_ROUTES = [
    ("Bole – Piassa", ["Bole", "Megenagna", "Piassa"], 35, 8, "Moderate", 25),
    ("Bole – Merkato", ["Bole", "Mexico", "Merkato"], 40, 6, "Busy", 30),
    ("Megenagna – Merkato", ["Megenagna", "Piassa", "Mexico", "Merkato"], 32, 10, "Available", 22),
    ("Piassa – Mexico", ["Piassa", "Mexico"], 18, 5, "Moderate", 15),
]

class TransportDB:
    def __init__(self, path=DB_PATH):
        self.path = str(path)
        self.initialize()

    def connect(self):
        return sqlite3.connect(self.path)

    def initialize(self):
        with self.connect() as con:
            con.execute("""CREATE TABLE IF NOT EXISTS stops (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                latitude REAL, longitude REAL
            )""")
            con.execute("""CREATE TABLE IF NOT EXISTS routes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                stops_json TEXT NOT NULL,
                minutes INTEGER NOT NULL,
                wait_minutes INTEGER NOT NULL,
                capacity TEXT NOT NULL,
                fare REAL NOT NULL DEFAULT 0,
                route_code TEXT, distance_km REAL NOT NULL DEFAULT 0, source TEXT, shape_json TEXT
            )""")
            con.execute("""CREATE TABLE IF NOT EXISTS vehicles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                route_name TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Simulated'
            )""")
            stop_cols = {row[1] for row in con.execute("PRAGMA table_info(stops)")}
            for col, typ in (("latitude", "REAL"), ("longitude", "REAL"), ("gtfs_stop_id", "TEXT")):
                if col not in stop_cols: con.execute("ALTER TABLE stops ADD COLUMN " + col + " " + typ)
            route_cols = {row[1] for row in con.execute("PRAGMA table_info(routes)")}
            for col, typ in (("route_code", "TEXT"), ("distance_km", "REAL NOT NULL DEFAULT 0"), ("source", "TEXT"), ("shape_json", "TEXT")):
                if col not in route_cols: con.execute("ALTER TABLE routes ADD COLUMN " + col + " " + typ)
            # Upgrade older generated labels to the official GTFS route code + vehicle suffix.
            con.execute("""UPDATE vehicles
                SET name = route_name || '-' || substr(name, -2)
                WHERE name LIKE 'Bus %' AND route_name <> ''""")
            if con.execute("SELECT COUNT(*) FROM stops").fetchone()[0] == 0:
                con.executemany("INSERT INTO stops(name) VALUES(?)", [(s,) for s in SEED_STOPS])
            if con.execute("SELECT COUNT(*) FROM routes").fetchone()[0] == 0:
                con.executemany(
                    "INSERT INTO routes(name,stops_json,minutes,wait_minutes,capacity,fare) VALUES(?,?,?,?,?,?)",
                    [(n, json.dumps(s), m, w, c, f) for n,s,m,w,c,f in SEED_ROUTES]
                )
            # Existing vehicles remain active by default; only an explicit admin action disables one.
            con.execute("UPDATE vehicles SET status='Active' WHERE status IS NULL OR status='' OR status='Simulated'")
            if con.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 0:
                con.executemany("INSERT INTO vehicles(name,route_name,status) VALUES(?,?,?)",
                    [("Demo 01", "Bole – Piassa", "Active"),
                     ("Demo 02", "Bole – Merkato", "Active"),
                     ("Demo 03", "Megenagna – Merkato", "Active")])

    def get_stops(self):
        with self.connect() as con:
            return [r[0] for r in con.execute("SELECT name FROM stops ORDER BY name")]

    def add_stop(self, name):
        name = name.strip()
        if not name:
            raise ValueError("Enter a stop name.")
        with self.connect() as con:
            con.execute("INSERT INTO stops(name) VALUES(?)", (name,))

    def delete_stop(self, name):
        with self.connect() as con:
            used = con.execute("SELECT COUNT(*) FROM routes WHERE stops_json LIKE ?",
                               ('%"' + name.replace('"', '') + '"%',)).fetchone()[0]
            if used:
                raise ValueError("This stop is used by a route. Edit or remove that route first.")
            con.execute("DELETE FROM stops WHERE name=?", (name,))

    def get_routes(self, include_shapes=True):
        shape_column = ",shape_json" if include_shapes else ""
        with self.connect() as con:
            rows = con.execute(
                "SELECT id,name,stops_json,minutes,wait_minutes,capacity,fare,route_code,distance_km,source" +
                shape_column + " FROM routes ORDER BY name"
            ).fetchall()
        routes = []
        for row in rows:
            item = {"id":row[0], "name":row[1], "stops":json.loads(row[2]), "minutes":row[3],
                    "wait":row[4], "capacity":row[5], "fare":row[6], "code":row[7] or "",
                    "distance_km":row[8] or 0, "source":row[9] or ""}
            if include_shapes:
                item["shape"] = json.loads(row[10]) if row[10] else []
            routes.append(item)
        return routes

    def get_route_shape(self, route_id):
        """Fetch one route geometry only when the map is ready to draw it."""
        with self.connect() as con:
            row = con.execute("SELECT shape_json FROM routes WHERE id=?", (route_id,)).fetchone()
        return json.loads(row[0]) if row and row[0] else []

    def sync_simulated_bus_fleet(self):
        """Keep a small bus-only demo fleet; preserve administrator active/inactive choices."""
        routes = self.get_routes(include_shapes=False)
        with self.connect() as con:
            existing = {row[0]: row[1] for row in
                        con.execute("SELECT name,status FROM vehicles").fetchall()}
            desired = {}
            for route in routes:
                code = route.get("code") or str(route.get("id"))
                count = 2 if float(route.get("distance_km") or 0) > 15 else 1
                for number in range(1, count + 1):
                    name = "{}-{}-{:02d}".format(code, route["id"], number)
                    desired[name] = route["name"]
            con.execute("DELETE FROM vehicles")
            con.executemany(
                "INSERT INTO vehicles(name,route_name,status) VALUES(?,?,?)",
                [(name, route_name, existing.get(name, "Active"))
                 for name, route_name in desired.items()]
            )
        return len(desired)

    def save_route(self, route_id, name, stops, minutes, wait, capacity, fare):
        name = name.strip()
        if not name or len(stops) < 2:
            raise ValueError("A route needs a name and at least two stops.")
        if len(set(stops)) != len(stops):
            raise ValueError("A route cannot repeat a stop.")
        if minutes <= 0 or wait < 0 or fare < 0:
            raise ValueError("Journey time must be positive; wait and fare cannot be negative.")
        with self.connect() as con:
            values = (name, json.dumps(stops, ensure_ascii=False), minutes, wait, capacity, fare)
            if route_id:
                con.execute("UPDATE routes SET name=?,stops_json=?,minutes=?,wait_minutes=?,capacity=?,fare=? WHERE id=?",
                            values + (route_id,))
            else:
                con.execute("INSERT INTO routes(name,stops_json,minutes,wait_minutes,capacity,fare) VALUES(?,?,?,?,?,?)", values)

    def delete_route(self, route_id):
        with self.connect() as con:
            con.execute("DELETE FROM routes WHERE id=?", (route_id,))

    def get_vehicles(self):
        with self.connect() as con:
            return [{"name":r[0], "route":r[1], "status":r[2]}
                    for r in con.execute("SELECT name,route_name,status FROM vehicles ORDER BY name")]

    def save_vehicle(self, old_name, name, route_name, status="Simulated"):
        name=name.strip()
        if not name or not route_name:
            raise ValueError("Vehicle name and route are required.")
        with self.connect() as con:
            if old_name:
                con.execute("UPDATE vehicles SET name=?,route_name=?,status=? WHERE name=?",
                            (name,route_name,status,old_name))
            else:
                con.execute("INSERT INTO vehicles(name,route_name,status) VALUES(?,?,?)",
                            (name,route_name,status))

    def delete_vehicle(self, name):
        with self.connect() as con:
            con.execute("DELETE FROM vehicles WHERE name=?", (name,))

    def set_vehicle_active(self, name, active):
        """Persist an administrator's activation choice for a vehicle."""
        with self.connect() as con:
            cur = con.execute("UPDATE vehicles SET status=? WHERE name=?",
                              ("Active" if active else "Inactive", name))
            if cur.rowcount == 0:
                raise ValueError("Vehicle was not found.")

    def replace_gtfs_network(self, records, stop_details=None):
        """Replace the imported GTFS network, including estimated fares and stop coordinates."""
        stop_details = stop_details or []
        details = {(s.get("name") or "").casefold(): s for s in stop_details if s.get("name")}
        with self.connect() as con:
            con.execute("DELETE FROM vehicles")
            con.execute("DELETE FROM routes")
            con.execute("DELETE FROM stops")
            # Keep all GTFS stops, even if they are not present in selected route directions.
            for detail in stop_details:
                name=(detail.get("name") or "").strip()
                if not name: continue
                con.execute("INSERT OR IGNORE INTO stops(name,latitude,longitude,gtfs_stop_id) VALUES(?,?,?,?)",
                    (name,detail.get("latitude"),detail.get("longitude"),detail.get("id")))
            seen = set()
            for r in records:
                for name in r["stops"]:
                    key = name.casefold()
                    if key in seen: continue
                    seen.add(key)
                    detail = details.get(key, {})
                    con.execute(
                        "INSERT OR IGNORE INTO stops(name,latitude,longitude,gtfs_stop_id) VALUES(?,?,?,?)",
                        (name, detail.get("latitude"), detail.get("longitude"), detail.get("id"))
                    )
                con.execute(
                    """INSERT INTO routes(name,stops_json,minutes,wait_minutes,capacity,fare,route_code,distance_km,source,shape_json)
                       VALUES(?,?,?,?,?,?,?,?,?,?)""",
                    (r["name"], json.dumps(r["stops"], ensure_ascii=False),
                     max(5, int(r.get("minutes") or round(r["distance_km"]*3))), 5, "Unverified",
                     float(r.get("fare", 0)), r["code"], r["distance_km"], r["source"],
                     json.dumps(r.get("shape", [])))
                )
