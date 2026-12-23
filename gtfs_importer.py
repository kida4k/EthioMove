"""Import the local Addis Ababa GTFS 2026 bus network into EthioMove."""
import csv
import math
from pathlib import Path

FILES=("agency.txt","routes.txt","stops.txt","trips.txt","stop_times.txt","shapes.txt")
ATTRIBUTION="Source: AddisMap + Digital Transport for Africa (DT4A), GTFS 2026, via Dandii. Verify upstream data terms before redistribution."

def _find_gtfs_dir():
    app_dir=Path(__file__).resolve().parent
    roots=(app_dir, app_dir.parent, app_dir.parent.parent)
    candidates=[]
    for root in roots:
        candidates.extend((
            root / "data" / "gtfs-2026" / "combined",
            root / "gtfs-2026" / "combined",
            root / "data" / "gtfs-2026",
            root / "gtfs-2026",
        ))
    for folder in candidates:
        if (folder / "routes.txt").is_file() and (folder / "stops.txt").is_file():
            return folder
    checked="\n".join(str(folder) for folder in candidates)
    raise FileNotFoundError(
        "EthioMove could not find your local GTFS files. It checked these folders:\n"
        + checked
        + "\n\nPlace the complete gtfs-2026 folder inside EthioMove-main\\data\\gtfs-2026\\combined\\ "
        "or put the combined folder beside EthioMove-main."
    )

def _rows(folder,name):
    path=folder/name
    if not path.is_file():
        raise FileNotFoundError("Required GTFS file is missing: "+str(path))
    with path.open("r",encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))

def _distance(points):
    total=0.0
    for a,b in zip(points,points[1:]):
        lat1,lon1=a;lat2,lon2=b
        p1,p2=math.radians(lat1),math.radians(lat2)
        dlat=math.radians(lat2-lat1);dlon=math.radians(lon2-lon1)
        h=math.sin(dlat/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dlon/2)**2
        total+=6371*2*math.asin(min(1,math.sqrt(h)))
    return total

def import_bus_feed(db):
    folder=_find_gtfs_dir()
    routes=[r for r in _rows(folder,"routes.txt") if r.get("route_type")=="3"]
    stops={s["stop_id"]:s for s in _rows(folder,"stops.txt")}
    trips={}
    for t in _rows(folder,"trips.txt"):
        trips.setdefault(t["route_id"],[]).append(t)
    stop_times={}
    for st in _rows(folder,"stop_times.txt"):
        stop_times.setdefault(st["trip_id"],[]).append(st)
    shapes={}
    shape_file=folder/"shapes.txt"
    if shape_file.is_file():
        for item in _rows(folder,"shapes.txt"):
            sid=item["shape_id"]
            shapes.setdefault(sid,[]).append((int(item.get("shape_pt_sequence") or 0),
                float(item["shape_pt_lat"]),float(item["shape_pt_lon"])))
    records=[]
    for route in routes:
        choices=trips.get(route["route_id"],[])
        best=None
        for trip in choices:
            seq=sorted(stop_times.get(trip["trip_id"],[]),
                       key=lambda x:int(x.get("stop_sequence") or 0))
            if best is None or len(seq)>len(best):
                best=seq
        if not best:
            continue
        stop_names=[]
        coords=[]
        for item in best:
            stop=stops.get(item["stop_id"])
            if not stop:
                continue
            name=(stop.get("stop_name") or item["stop_id"]).strip()
            if name and (not stop_names or stop_names[-1]!=name):
                stop_names.append(name)
            try:
                coords.append((float(stop["stop_lat"]),float(stop["stop_lon"])))
            except (ValueError,KeyError):
                pass
        if len(stop_names)<2:
            continue
        shape_id=next((t.get("shape_id") for t in choices
                       if t.get("shape_id") in shapes),None)
        if shape_id:
            shape=sorted(shapes[shape_id])
            coords=[(point[1],point[2]) for point in shape]
        distance=round(_distance(coords),2) if len(coords)>1 else 0.0
        code=(route.get("route_short_name") or route["route_id"]).strip()
        records.append({
            "code":code,
            "name":(route.get("route_long_name") or code).strip(),
            "stops":stop_names,
            "distance_km":distance,
            "route_id":route["route_id"],
            "source":ATTRIBUTION,
            "shape":coords
        })
    if not records:
        raise RuntimeError("Local GTFS files were found, but no usable bus routes were built. Check routes.txt, trips.txt and stop_times.txt.")
    db.replace_gtfs_network(records)
    return {
        "routes":len(records),
        "stops":len({stop for route in records for stop in route["stops"]}),
        "vehicles":len(records)*2,
        "source_folder":str(folder),
        "attribution":ATTRIBUTION
    }
