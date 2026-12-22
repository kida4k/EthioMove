"""Simple simulated vehicle movement. No GPS hardware or live feed is used."""
class VehicleSimulator:
    def __init__(self):
        self.vehicles = [
            {"name": "Demo 01", "position": 0.12, "speed": 0.004},
            {"name": "Demo 02", "position": 0.48, "speed": 0.006},
            {"name": "Demo 03", "position": 0.82, "speed": 0.003},
        ]

    def advance(self):
        for vehicle in self.vehicles:
            vehicle["position"] += vehicle["speed"]
            if vehicle["position"] > 0.94:
                vehicle["position"] = 0.06
