"""Import Addis Ababa's GTFS 2026 bus network and estimate fares for the demo."""
import csv
import math
import tempfile
import zipfile
from pathlib import Path

ATTRIBUTION = "GTFS 2026 Addis Ababa bus feed"
FARE_BASIS = "Estimated ETB fare by full-route distance; not an official operator tariff."

def _find_gtfs_dir():
    app_dir = Path(__file__).resolve().parent
    roots = (app_dir, app_dir.parent, app_dir.parent.parent)
    candidates = []
    for root in roots:
        candidates.extend((
            root / "data" / "gtfs-2026" / "combined",
            root / "gtfs-2026" / "combined",
            root / "data" / "gtfs-2026",
            root / "gtfs-2026",
            root / "Data" / "GTFS-2026" / "combined",
        ))
    for folder in candidates:
        if (folder / "routes.txt").is_file() and (folder / "stops.txt").is_file():
            return folder
    archives = []
    for root in roots:
        archives.extend((
            root / "data" / "gtfs-2026" / "combined.zip",
            root / "Data" / "GTFS-2026" / "combined.zip",
        ))
    for archive in archives:
        if archive.is_file():
            target = Path(tempfile.gettempdir()) / "ethiomove-gtfs-2026"
            target.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(archive) as bundle:
                allowed = {"agency.txt", "routes.txt", "stops.txt", "trips.txt", "stop_times.txt", "shapes.txt"}
                for member in bundle.namelist():
                    if Path(member).name in allowed and Path(member).name == member:
                        bundle.extract(member, target)
            if (target / "routes.txt").is_file() and (target / "stops.txt").is_file():
                return target
    raise FileNotFoundError("GTFS feed not found. Add routes.txt, stops.txt, trips.txt and stop_times.txt under data/gtfs-2026/combined/.")

def _rows(folder, name, required=True):
    path = folder / name
    if not path.is_file():
        if required:
            raise FileNotFoundError("Required GTFS file is missing: " + str(path))
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

def _distance(points):
    total = 0.0
    for a, b in zip(points, points[1:]):
        lat1, lon1 = a
        lat2, lon2 = b
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dlat, dlon = math.radians(lat2-lat1), math.radians(lon2-lon1)
        h = math.sin(dlat/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dlon/2)**2
        total += 6371 * 2 * math.asin(min(1, math.sqrt(h)))
    return total

def estimate_route_fare(distance_km):
    """Illustrative one-way fare estimate, rounded to simple ETB bands."""
    km = max(0.0, float(distance_km or 0))
    if km <= 5: return 10.0
    if km <= 10: return 15.0
    if km <= 15: return 20.0
    if km <= 20: return 25.0
    if km <= 30: return 30.0
    return 35.0

def import_bus_feed(db):
    folder = _find_gtfs_dir()
    routes = [r for r in _rows(folder, "routes.txt") if r.get("route_type") == "3"]
    stops = {s["stop_id"]: s for s in _rows(folder, "stops.txt")}
    trips = {}
    for trip in _rows(folder, "trips.txt"):
        trips.setdefault(trip["route_id"], []).append(trip)
    stop_times = {}
    for item in _rows(folder, "stop_times.txt"):
        stop_times.setdefault(item["trip_id"], []).append(item)
    shapes = {}
    for item in _rows(folder, "shapes.txt", required=False):
        sid = item.get("shape_id")
        if sid:
            shapes.setdefault(sid, []).append((int(item.get("shape_pt_sequence") or 0),
                float(item["shape_pt_lat"]), float(item["shape_pt_lon"])))
    records = []
    for route in routes:
        choices = trips.get(route["route_id"], [])
        best = None
        for trip in choices:
            seq = sorted(stop_times.get(trip["trip_id"], []),
                         key=lambda x: int(x.get("stop_sequence") or 0))
            if best is None or len(seq) > len(best): best = seq
        if not best: continue
        stop_names, coords = [], []
        for item in best:
            stop = stops.get(item["stop_id"])
            if not stop: continue
            name = (stop.get("stop_name") or item["stop_id"]).strip()
            if name and (not stop_names or stop_names[-1] != name): stop_names.append(name)
            try:
                point = (float(stop["stop_lat"]), float(stop["stop_lon"]))
                if not coords or point != coords[-1]: coords.append(point)
            except (ValueError, KeyError): pass
        if len(stop_names) < 2: continue
        shape_id = next((t.get("shape_id") for t in choices if t.get("shape_id") in shapes), None)
        if shape_id:
            coords = [(p[1], p[2]) for p in sorted(shapes[shape_id])]
        distance = round(_distance(coords), 2) if len(coords) > 1 else 0.0
        code = (route.get("route_short_name") or route["route_id"]).strip()
        records.append({
            "code": code, "name": (route.get("route_long_name") or code).strip(),
            "stops": stop_names, "distance_km": distance,
            "fare": estimate_route_fare(distance), "route_id": route["route_id"],
            "source": ATTRIBUTION + " | " + FARE_BASIS, "shape": coords
        })
    if not records:
        raise RuntimeError("GTFS files were found, but no usable bus routes could be imported.")
    db.replace_gtfs_network(records)
    return {"routes": len(records),
            "stops": len({stop for route in records for stop in route["stops"]}),
            "vehicles": len(records) * 2, "source_folder": str(folder),
            "fare_basis": FARE_BASIS}
