"""Import the packaged Addis Ababa GTFS bus network or a local combined GTFS feed."""
import csv
import gzip
import json
import math
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

ATTRIBUTION = "GTFS 2026 Addis Ababa bus feed"
FARE_BASIS = "Estimated ETB fare by full-direction distance; not an official operator tariff."
APP_DIR = Path(__file__).resolve().parent
PACKAGE = APP_DIR / "data" / "gtfs-2026" / "combined" / "network.json.gz"

def _distance(points):
    total = 0.0
    for a, b in zip(points, points[1:]):
        lat1, lon1 = a; lat2, lon2 = b
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dlat, dlon = math.radians(lat2-lat1), math.radians(lon2-lon1)
        h = math.sin(dlat/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dlon/2)**2
        total += 6371 * 2 * math.asin(min(1, math.sqrt(h)))
    return total

def estimate_route_fare(distance_km):
    km = max(0.0, float(distance_km or 0))
    if km <= 5: return 10.0
    if km <= 10: return 15.0
    if km <= 15: return 20.0
    if km <= 20: return 25.0
    if km <= 30: return 30.0
    return 35.0

def _read_package():
    if not PACKAGE.is_file():
        return None
    with gzip.open(PACKAGE, "rt", encoding="utf-8") as stream:
        data = json.load(stream)
    return data["routes"], data.get("stops", [])

def _find_gtfs_dir():
    roots = (APP_DIR, APP_DIR.parent, APP_DIR.parent.parent)
    candidates = []
    for root in roots:
        candidates.extend((
            root / "data" / "gtfs-2026" / "combined",
            root / "gtfs-2026" / "combined",
            root / "data" / "gtfs-2026",
            root / "gtfs-2026",
            root / "Data" / "GTFS-2026" / "combined",
            root / "Data" / "GTFS-2026",
            root / "Data" / "gtfs",
            root / "data" / "gtfs",
        ))
    for folder in candidates:
        if (folder / "routes.txt").is_file() and (folder / "stops.txt").is_file():
            return folder
    for root in roots:
        for archive in (root / "data" / "gtfs-2026" / "combined.zip",
                        root / "Data" / "GTFS-2026" / "combined.zip"):
            if archive.is_file():
                target = Path(tempfile.gettempdir()) / "ethiomove-gtfs-2026"
                target.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(archive) as bundle:
                    for member in bundle.namelist():
                        p = Path(member)
                        if p.name.endswith(".txt") and len(p.parts) <= 2:
                            bundle.extract(member, target)
                for candidate in (target, target / "combined"):
                    if (candidate / "routes.txt").is_file() and (candidate / "stops.txt").is_file():
                        return candidate
    raise FileNotFoundError("GTFS data missing. Expected Data/gtfs/routes.txt, stops.txt, trips.txt and stop_times.txt.")

def _rows(folder, name, required=True):
    path = folder / name
    if not path.is_file():
        if required: raise FileNotFoundError("Required GTFS file is missing: " + str(path))
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

def _import_text_feed():
    folder = _find_gtfs_dir()
    route_rows = [r for r in _rows(folder, "routes.txt") if str(r.get("route_type", "")).strip() == "3"]
    stop_rows = _rows(folder, "stops.txt")
    stops = {s["stop_id"]: s for s in stop_rows if s.get("stop_id")}
    trips_by_key = defaultdict(list)
    for trip in _rows(folder, "trips.txt"):
        trips_by_key[(trip.get("route_id", ""), trip.get("direction_id", "0") or "0")].append(trip)
    stop_times = defaultdict(list)
    for item in _rows(folder, "stop_times.txt"):
        stop_times[item["trip_id"]].append(item)
    shapes = defaultdict(list)
    for item in _rows(folder, "shapes.txt", required=False):
        try:
            shapes[item["shape_id"]].append((int(item.get("shape_pt_sequence") or 0),
                float(item["shape_pt_lat"]), float(item["shape_pt_lon"])))
        except (KeyError, TypeError, ValueError):
            pass
    details = []
    for s in stop_rows:
        try: lat, lon = float(s.get("stop_lat", "")), float(s.get("stop_lon", ""))
        except (TypeError, ValueError): lat, lon = None, None
        details.append({"id": s.get("stop_id", ""), "name": (s.get("stop_name") or s.get("stop_id") or "").strip(),
                        "latitude": lat, "longitude": lon})
    records = []
    for route in route_rows:
        rid = route.get("route_id", "")
        directions = sorted((d, ts) for (r, d), ts in trips_by_key.items() if r == rid)
        for direction, choices in directions:
            candidates = []
            for trip in choices:
                seq = sorted(stop_times.get(trip.get("trip_id", ""), []),
                             key=lambda x: int(x.get("stop_sequence") or 0))
                if len(seq) >= 2: candidates.append((len(seq), trip, seq))
            if not candidates: continue
            _, selected, seq = max(candidates, key=lambda x: x[0])
            names, coords = [], []
            for item in seq:
                stop = stops.get(item.get("stop_id"))
                if not stop: continue
                name = (stop.get("stop_name") or item.get("stop_id") or "").strip()
                if name and (not names or names[-1] != name): names.append(name)
                try: coords.append((float(stop["stop_lat"]), float(stop["stop_lon"])))
                except (TypeError, ValueError, KeyError): pass
            if len(names) < 2: continue
            shape_points = sorted(shapes.get(selected.get("shape_id", ""), []))
            if shape_points:
                coords = [(p[1], p[2]) for p in shape_points]
            km = round(_distance(coords), 2) if len(coords) > 1 else 0.0
            # Keep map geometry compact while retaining the measured distance from every shape point.
            if len(coords) > 24:
                idx = sorted(set(round(i*(len(coords)-1)/23) for i in range(24)))
                geometry = [[round(coords[i][0], 6), round(coords[i][1], 6)] for i in idx]
            else:
                geometry = [[round(a, 6), round(b, 6)] for a, b in coords]
            code = (route.get("route_short_name") or rid).strip()
            direction_label = "Direction " + (str(int(direction)+1) if str(direction).isdigit() else str(direction))
            base = (route.get("route_long_name") or code).strip()
            try:
                def seconds(v):
                    h, m, s = map(int, str(v).split(":")); return h*3600+m*60+s
                minutes = max(5, round((seconds(seq[-1]["arrival_time"]) - seconds(seq[0]["departure_time"])) / 60))
            except (KeyError, ValueError, TypeError):
                minutes = max(5, round(km*3))
            records.append({"route_id": rid, "code": code, "name": base + " — " + direction_label,
                "direction": direction_label, "direction_id": str(direction), "stops": names,
                "distance_km": km, "fare": estimate_route_fare(km), "minutes": minutes,
                "source": ATTRIBUTION + "; fare estimated, not official.",
                "shape": geometry})
    if not records:
        raise RuntimeError("GTFS files were found, but no usable bus route directions could be imported.")
    # Preserve every usable GTFS route direction. A bus route number can
    # have multiple direction records (for example inbound and outbound).
    records.sort(key=lambda item: (str(item.get("code", "")).casefold(),
                                   str(item.get("direction_id", "")),
                                   str(item.get("name", "")).casefold()))
    return records, details

def import_bus_feed(db):
    packaged = _read_package()
    records, stop_details = packaged if packaged else _import_text_feed()
    db.replace_gtfs_network(records, stop_details=stop_details)
    vehicle_count = db.sync_simulated_bus_fleet()
    return {"routes": len(records), "stops": len({s for r in records for s in r["stops"]}),
            "vehicles": vehicle_count, "fare_basis": FARE_BASIS,
            "source": "Packaged GTFS 2026" if packaged else "Local GTFS 2026",
            "attribution": ATTRIBUTION + ". " + FARE_BASIS}
