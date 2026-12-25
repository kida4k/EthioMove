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
                status TEXT NOT NULL DEFAULT 'Simulated',
                vehicle_type TEXT NOT NULL DEFAULT 'Bus',
                is_active INTEGER NOT NULL DEFAULT 1
            )""")
            stop_cols = {row[1] for row in con.execute("PRAGMA table_info(stops)")}
            for col, typ in (("latitude", "REAL"), ("longitude", "REAL"), ("gtfs_stop_id", "TEXT")):
                if col not in stop_cols: con.execute("ALTER TABLE stops ADD COLUMN " + col + " " + typ)
            route_cols = {row[1] for row in con.execute("PRAGMA table_info(routes)")}
            for col, typ in (("route_code", "TEXT"), ("distance_km", "REAL NOT NULL DEFAULT 0"), ("source", "TEXT"), ("shape_json", "TEXT")):
                if col not in route_cols: con.execute("ALTER TABLE routes ADD COLUMN " + col + " " + typ)
            vehicle_cols = {row[1] for row in con.execute("PRAGMA table_info(vehicles)")}
            if "vehicle_type" not in vehicle_cols:
                con.execute("ALTER TABLE vehicles ADD COLUMN vehicle_type TEXT NOT NULL DEFAULT 'Bus'")
            if "is_active" not in vehicle_cols:
                con.execute("ALTER TABLE vehicles ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1")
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
            if con.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 0:
                con.executemany("INSERT INTO vehicles(name,route_name,status) VALUES(?,?,?)",
                    [("Demo 01", "Bole – Piassa", "Simulated"),
                     ("Demo 02", "Bole – Merkato", "Simulated"),
                     ("Demo 03", "Megenagna – Merkato", "Simulated")])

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

    def get_routes(self):
        with self.connect() as con:
            rows = con.execute("SELECT id,name,stops_json,minutes,wait_minutes,capacity,fare,route_code,distance_km,source,shape_json FROM routes ORDER BY name").fetchall()
        return [{"id":r[0], "name":r[1], "stops":json.loads(r[2]), "minutes":r[3],
                 "wait":r[4], "capacity":r[5], "fare":r[6], "code":r[7] or "", "distance_km":r[8] or 0, "source":r[9] or "", "shape":json.loads(r[10]) if r[10] else []} for r in rows]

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
            return [{"name":r[0], "route":r[1], "status":r[2], "type":r[3], "active":bool(r[4])}
                    for r in con.execute("SELECT name,route_name,status,vehicle_type,is_active FROM vehicles ORDER BY vehicle_type,name")]

    def save_vehicle(self, old_name, name, route_name, status="Simulated", vehicle_type="Bus"):
        name=name.strip()
        if not name or not route_name:
            raise ValueError("Vehicle name and route are required.")
        if vehicle_type not in ("Bus", "Taxi"):
            raise ValueError("Vehicle type must be Bus or Taxi.")
        with self.connect() as con:
            if old_name:
                con.execute("UPDATE vehicles SET name=?,route_name=?,status=?,vehicle_type=? WHERE name=?",
                            (name,route_name,status,vehicle_type,old_name))
            else:
                con.execute("INSERT INTO vehicles(name,route_name,status,vehicle_type,is_active) VALUES(?,?,?,?,1)",
                            (name,route_name,status,vehicle_type))

    def set_vehicle_active(self, name, active):
        with self.connect() as con:
            con.execute("UPDATE vehicles SET is_active=? WHERE name=?", (1 if active else 0, name))

    def delete_vehicle(self, name):
        with self.connect() as con:
            con.execute("DELETE FROM vehicles WHERE name=?", (name,))

    def replace_gtfs_network(self, records, stop_details=None):
        """Replace the imported GTFS network, including estimated fares and stop coordinates."""
        stop_details = stop_details or []
        details = {(s.get("name") or "").casefold(): s for s in stop_details if s.get("name")}
        with self.connect() as con:
            con.execute("DELETE FROM vehicles")
            con.execute("DELETE FROM routes")
            con.execute("DELETE FROM stops")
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
                for suffix in ("01", "02"):
                    con.execute(
                        "INSERT INTO vehicles(name,route_name,status,vehicle_type,is_active) VALUES(?,?,?,?,1)",
                        (r["code"] + "-" + str(r.get("direction_id", "0")) + "-" + suffix,
                         r["name"], "Simulated", "Bus")
                    )
            # Add ten taxis evenly across the same route list.
            route_count = len(records)
            for taxi_index in range(10 if route_count else 0):
                route_index = round(taxi_index * (route_count - 1) / 9) if route_count > 1 else 0
                route = records[route_index]
                con.execute(
                    "INSERT INTO vehicles(name,route_name,status,vehicle_type,is_active) VALUES(?,?,?,?,1)",
                    ("TAXI-{:02d}".format(taxi_index + 1), route["name"], "Simulated", "Taxi")
                )
