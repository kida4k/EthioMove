"""Local simulated vehicle movement. No GPS hardware or live feed is used."""
class VehicleSimulator:
    def __init__(self, vehicle_records=None):
        records = ([{"name": "Demo 01"}, {"name": "Demo 02"}, {"name": "Demo 03"}]
                   if vehicle_records is None else vehicle_records)
        speeds = (0.004, 0.006, 0.003, 0.005)
        starts = (0.12, 0.48, 0.82, 0.28)
        self.vehicles = [
            {"name": record["name"], "route": record.get("route", ""),
             "position": starts[i % len(starts)], "speed": speeds[i % len(speeds)]}
            for i, record in enumerate(records)
        ]

    def advance(self):
        for vehicle in self.vehicles:
            vehicle["position"] += vehicle["speed"]
            if vehicle["position"] > 0.94:
                vehicle["position"] = 0.06
