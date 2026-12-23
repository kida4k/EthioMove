"""Import the Addis Ababa GTFS bus network, preserving route directions and stop geometry."""
import csv
import math
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

ATTRIBUTION = "GTFS 2026 Addis Ababa bus feed"
FARE_BASIS = "Estimated ETB fare by full-direction distance; not an official operator tariff."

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
            root / "Data" / "GTFS-2026",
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
                # Extract the complete combined feed, including calendars and frequencies.
                for member in bundle.namelist():
                    path = Path(member)
                    if path.name.endswith(".txt") and len(path.parts) <= 2:
                        bundle.extract(member, target)
            for candidate in (target, target / "combined"):
                if (candidate / "routes.txt").is_file() and (candidate / "stops.txt").is_file():
                    return candidate
    raise FileNotFoundError(
        "GTFS feed not found. Place the combined GTFS files in "
        "Data/GTFS-2026/combined/ or data/gtfs-2026/combined/."
    )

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
    """Illustrative one-way fare estimate, not an official tariff."""
    km = max(0.0, float(distance_km or 0))
    if km <= 5: return 10.0
    if km <= 10: return 15.0
    if km <= 15: return 20.0
    if km <= 20: return 25.0
    if km <= 30: return 30.0
    return 35.0

def import_bus_feed(db):
    folder = _find_gtfs_dir()
    routes = [r for r in _rows(folder, "routes.txt")
              if str(r.get("route_type", "")).strip() == "3"]
    stop_rows = _rows(folder, "stops.txt")
    stops = {s["stop_id"]: s for s in stop_rows if s.get("stop_id")}
    trips = _rows(folder, "trips.txt")
    trips_by_route_direction = {}
    for trip in trips:
        key = (trip.get("route_id", ""), trip.get("direction_id", "0") or "0")
        trips_by_route_direction.setdefault(key, []).append(trip)

    stop_times = {}
    for item in _rows(folder, "stop_times.txt"):
        stop_times.setdefault(item["trip_id"], []).append(item)

    shapes = {}
    for item in _rows(folder, "shapes.txt", required=False):
        sid = item.get("shape_id")
        if sid:
            try:
                shapes.setdefault(sid, []).append((
                    int(item.get("shape_pt_sequence") or 0),
                    float(item["shape_pt_lat"]), float(item["shape_pt_lon"])
                ))
            except (TypeError, ValueError, KeyError):
                continue

    # Frequencies are retained as descriptive headway metadata where available.
    frequency_rows = _rows(folder, "frequencies.txt", required=False)
    headways = {}
    for row in frequency_rows:
        try:
            seconds = int(row.get("headway_secs") or 0)
            if seconds > 0:
                headways.setdefault(row.get("trip_id", ""), []).append(round(seconds / 60))
        except (TypeError, ValueError):
            pass

    records = []
    stop_details = []
    for stop in stop_rows:
        try:
            lat, lon = float(stop.get("stop_lat", "")), float(stop.get("stop_lon", ""))
        except (TypeError, ValueError):
            lat, lon = None, None
        stop_details.append({
            "id": stop.get("stop_id", ""),
            "name": (stop.get("stop_name") or stop.get("stop_id") or "").strip(),
            "latitude": lat, "longitude": lon,
        })

    for route in routes:
        route_id = route.get("route_id", "")
        direction_groups = {
            direction: choices
            for (rid, direction), choices in trips_by_route_direction.items()
            if rid == route_id
        }
        for direction_id, choices in sorted(direction_groups.items()):
            candidates = []
            for trip in choices:
                seq = sorted(
                    stop_times.get(trip.get("trip_id", ""), []),
                    key=lambda x: int(x.get("stop_sequence") or 0)
                )
                if len(seq) >= 2:
                    candidates.append((len(seq), trip, seq))
            if not candidates:
                continue
            _, selected_trip, best = max(candidates, key=lambda item: item[0])

            stop_names, coords = [], []
            for item in best:
                stop = stops.get(item.get("stop_id"))
                if not stop:
                    continue
                name = (stop.get("stop_name") or item.get("stop_id") or "").strip()
                if name and (not stop_names or stop_names[-1] != name):
                    stop_names.append(name)
                try:
                    point = (float(stop["stop_lat"]), float(stop["stop_lon"]))
                    if not coords or point != coords[-1]:
                        coords.append(point)
                except (ValueError, KeyError, TypeError):
                    pass
            if len(stop_names) < 2:
                continue

            shape_id = selected_trip.get("shape_id")
            if shape_id and shape_id in shapes:
                coords = [(p[1], p[2]) for p in sorted(shapes[shape_id])]
            distance = round(_distance(coords), 2) if len(coords) > 1 else 0.0
            code = (route.get("route_short_name") or route_id).strip()
            direction_label = "Direction " + str(int(direction_id) + 1) if str(direction_id).isdigit() else "Direction " + str(direction_id)
            base_name = (route.get("route_long_name") or code).strip()
            name = base_name + " — " + direction_label
            trip_headways = headways.get(selected_trip.get("trip_id", ""), [])
            records.append({
                "code": code, "name": name, "direction": direction_label,
                "direction_id": str(direction_id), "route_id": route_id,
                "trip_id": selected_trip.get("trip_id", ""),
                "stops": stop_names, "distance_km": distance,
                "fare": estimate_route_fare(distance),
                "source": ATTRIBUTION + " | " + FARE_BASIS,
                "shape": coords,
                "headway_minutes": min(trip_headways) if trip_headways else None,
            })

    if not records:
        raise RuntimeError("GTFS files were found, but no usable bus route directions could be imported.")
    db.replace_gtfs_network(records, stop_details=stop_details)
    return {
        "routes": len(records),
        "stops": len({stop for route in records for stop in route["stops"]}),
        "vehicles": len(records) * 2,
        "source_folder": str(folder),
        "fare_basis": FARE_BASIS,
    }
