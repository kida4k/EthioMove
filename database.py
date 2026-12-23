"""SQLite storage for the EthioMove school-project prototype."""
import json
import os
import sqlite3
from pathlib import Path

DB_PATH = Path(os.environ.get("ETHIOMOVE_DB_PATH", str(Path(__file__).with_name("ethiomove.db")))).expanduser()

class TransportDB:
    def __init__(self, path=DB_PATH):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self):
        return sqlite3.connect(self.path)

    def initialize(self):
        with self.connect() as con:
            con.execute("""CREATE TABLE IF NOT EXISTS stops (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                latitude REAL, longitude REAL, gtfs_stop_id TEXT
            )""")
            con.execute("""CREATE TABLE IF NOT EXISTS routes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                stops_json TEXT NOT NULL,
                minutes INTEGER NOT NULL,
                wait_minutes INTEGER NOT NULL,
                capacity TEXT NOT NULL,
                fare REAL NOT NULL DEFAULT 0,
                route_code TEXT, distance_km REAL NOT NULL DEFAULT 0, source TEXT, shape_json TEXT,
                direction TEXT, direction_id TEXT, gtfs_route_id TEXT, headway_minutes INTEGER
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
            for col, typ in (("route_code", "TEXT"), ("distance_km", "REAL NOT NULL DEFAULT 0"), ("source", "TEXT"), ("shape_json", "TEXT"), ("direction", "TEXT"), ("direction_id", "TEXT"), ("gtfs_route_id", "TEXT"), ("headway_minutes", "INTEGER")):
                if col not in route_cols: con.execute("ALTER TABLE routes ADD COLUMN " + col + " " + typ)
            # Upgrade older generated labels to the official GTFS route code + vehicle suffix.
            con.execute("""UPDATE vehicles
                SET name = route_name || '-' || substr(name, -2)
                WHERE name LIKE 'Bus %' AND route_name <> ''""")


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
            rows = con.execute("SELECT id,name,stops_json,minutes,wait_minutes,capacity,fare,route_code,distance_km,source,shape_json,direction,direction_id,gtfs_route_id,headway_minutes FROM routes ORDER BY name").fetchall()
        return [{"id":r[0], "name":r[1], "stops":json.loads(r[2]), "minutes":r[3],
                 "wait":r[4], "capacity":r[5], "fare":r[6], "code":r[7] or "", "distance_km":r[8] or 0, "source":r[9] or "", "shape":json.loads(r[10]) if r[10] else [], "direction":r[11] or "", "direction_id":r[12] or "", "gtfs_route_id":r[13] or "", "headway_minutes":r[14]} for r in rows]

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
            row = con.execute("SELECT name FROM routes WHERE id=?", (route_id,)).fetchone()
            if row:
                con.execute("DELETE FROM vehicles WHERE route_name=?", (row[0],))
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

    def seed_manual_network(self, count=60):
        """Create editable draft routes and two demo buses per route on a fresh database."""
        with self.connect() as con:
            existing = con.execute("SELECT COUNT(*) FROM routes").fetchone()[0]
            if existing:
                gtfs_count = con.execute("SELECT COUNT(*) FROM routes WHERE source LIKE '%GTFS%'").fetchone()[0]
                if gtfs_count == existing:
                    # Replace the previous imported demo feed with the requested manual starter set.
                    con.execute("DELETE FROM vehicles")
                    con.execute("DELETE FROM routes")
                    con.execute("DELETE FROM stops")
                else:
                    return
            for i in range(1, count + 1):
                name = f"Draft Route {i:02d}"
                con.execute(
                    """INSERT INTO routes(name,stops_json,minutes,wait_minutes,capacity,fare,route_code,source)
                       VALUES(?,?,?,?,?,?,?,?)""",
                    (name, "[]", 0, 0, "Not set", 0, f"R{i:02d}", "Manual draft — details need admin entry")
                )
                for suffix in ("01", "02"):
                    con.execute(
                        "INSERT INTO vehicles(name,route_name,status) VALUES(?,?,?)",
                        (f"R{i:02d}-{suffix}", name, "Simulated")
                    )

    def replace_gtfs_network(self, records, stop_details=None):
        """Replace imported GTFS data atomically, retaining stop IDs and coordinates."""
        stop_details = stop_details or []
        with self.connect() as con:
            con.execute("DELETE FROM vehicles")
            con.execute("DELETE FROM routes")
            con.execute("DELETE FROM stops")
            by_name = {}
            for stop in stop_details:
                name = (stop.get("name") or "").strip()
                if name and name.casefold() not in by_name:
                    by_name[name.casefold()] = stop
            seen = set()
            for r in records:
                for stop_name in r["stops"]:
                    key = stop_name.casefold()
                    if key in seen:
                        continue
                    seen.add(key)
                    detail = by_name.get(key, {})
                    con.execute(
                        "INSERT OR IGNORE INTO stops(name,latitude,longitude,gtfs_stop_id) VALUES(?,?,?,?)",
                        (stop_name, detail.get("latitude"), detail.get("longitude"), detail.get("id"))
                    )
                con.execute(
                    """INSERT INTO routes(
                        name,stops_json,minutes,wait_minutes,capacity,fare,route_code,
                        distance_km,source,shape_json,direction,direction_id,gtfs_route_id,headway_minutes
                    ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        r["name"], json.dumps(r["stops"], ensure_ascii=False),
                        max(5, round(r["distance_km"] * 3)), 5, "Unverified",
                        r.get("fare", 0), r["code"], r["distance_km"], r["source"],
                        json.dumps(r.get("shape", [])), r.get("direction", ""),
                        r.get("direction_id", ""), r.get("route_id", ""),
                        r.get("headway_minutes")
                    )
                )
                # These are clearly simulated demo vehicles, not actual fleet registrations.
                for suffix in ("01", "02"):
                    vehicle_name = r["code"] + "-" + str(r.get("direction_id", "0")) + "-" + suffix
                    con.execute(
                        "INSERT OR IGNORE INTO vehicles(name,route_name,status) VALUES(?,?,?)",
                        (vehicle_name, r["name"], "Simulated")
                    )
