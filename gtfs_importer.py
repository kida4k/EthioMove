"""Import AddisMap/DT4A GTFS 2026 bus routes into EthioMove.
The GTFS source is downloaded from Dandii's public repository at user request.
"""
import csv, io, math, urllib.request
from pathlib import Path
BASE="https://raw.githubusercontent.com/rabira-hierpa/dandii/main/data/gtfs-2026/combined/"
FILES=("routes.txt","stops.txt","trips.txt","stop_times.txt","shapes.txt")
ATTRIBUTION="Source: AddisMap + Digital Transport for Africa (DT4A), GTFS 2026, via Dandii. Verify upstream data terms before redistribution."

def _download(name):
    req=urllib.request.Request(BASE+name,headers={"User-Agent":"EthioMove-school-project/1.0"})
    with urllib.request.urlopen(req,timeout=60) as response:return response.read().decode("utf-8-sig")

def _rows(name):
    # Prefer the user's local GTFS copy; use the online source only as a fallback.
    local_file = Path(__file__).resolve().parent / "data" / "gtfs-2026" / "combined" / name
    if local_file.is_file():
        with local_file.open("r", encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))
    return list(csv.DictReader(io.StringIO(_download(name))))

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
    routes=[r for r in _rows("routes.txt") if r.get("route_type")=="3"]
    stops={s["stop_id"]:s for s in _rows("stops.txt")}
    trips={}
    for t in _rows("trips.txt"):trips.setdefault(t["route_id"],[]).append(t)
    stop_times={}
    for st in _rows("stop_times.txt"):
        stop_times.setdefault(st["trip_id"],[]).append(st)
    shapes={}
    for s in _rows("shapes.txt"):
        sid=s["shape_id"]
        shapes.setdefault(sid,[]).append((int(s.get("shape_pt_sequence") or 0),float(s["shape_pt_lat"]),float(s["shape_pt_lon"])))
    records=[]
    for route in routes:
        choices=trips.get(route["route_id"],[])
        best=None
        for trip in choices:
            seq=sorted(stop_times.get(trip["trip_id"],[]),key=lambda x:int(x.get("stop_sequence") or 0))
            if best is None or len(seq)>len(best):best=seq
        if not best:continue
        stop_names=[]
        coords=[]
        for item in best:
            stop=stops.get(item["stop_id"])
            if not stop:continue
            name=(stop.get("stop_name") or item["stop_id"]).strip()
            if name and (not stop_names or stop_names[-1]!=name):stop_names.append(name)
            try:coords.append((float(stop["stop_lat"]),float(stop["stop_lon"])))
            except (ValueError,KeyError):pass
        if len(stop_names)<2:continue
        shape_id=next((t["shape_id"] for t in choices if t.get("shape_id") in shapes),None)
        if shape_id:
            shape=sorted(shapes[shape_id])
            coords=[(x[1],x[2]) for x in shape]
        distance=round(_distance(coords),2) if len(coords)>1 else 0.0
        code=route.get("route_short_name") or route["route_id"]
        records.append({"code":code,"name":route.get("route_long_name") or code,
                        "stops":stop_names,"distance_km":distance,
                        "route_id":route["route_id"],"source":ATTRIBUTION,
                        "shape":coords})
    if not records:raise RuntimeError("No usable bus routes were found in the downloaded GTFS feed.")
    db.replace_gtfs_network(records)
    return {"routes":len(records),"stops":len({s for r in records for s in r["stops"]}),
            "vehicles":len(records)*2,"attribution":ATTRIBUTION}
