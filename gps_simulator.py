"""Local simulated vehicle movement. No GPS hardware or live feed is used."""
class VehicleSimulator:
    def __init__(self, vehicle_records=None):
        records = ([{"name": "Bus 01"}, {"name": "Bus 02"}, {"name": "Bus 03"}]
                   if vehicle_records is None else vehicle_records)
        speeds = (0.00018, 0.00022, 0.00016, 0.00020)
        starts = (0.12, 0.48, 0.82, 0.28)
        self.vehicles = [
            {"name": record["name"], "route": record.get("route", ""),
             "status": record.get("status", "Active"),
             "position": starts[i % len(starts)], "speed": speeds[i % len(speeds)]}
            for i, record in enumerate(records)
        ]

    def advance(self):
        for vehicle in self.vehicles:
            vehicle["position"] += vehicle["speed"]
            if vehicle["position"] > 0.94:
                vehicle["position"] = 0.06
