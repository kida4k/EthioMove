"""OpenStreetMap-based Addis Ababa map for EthioMove (Tkinter)."""
import tkinter as tk

try:
    import tkintermapview
except ImportError as exc:
    raise ImportError(
        "The Addis Ababa map needs tkintermapview. Install it with: "
        "py -m pip install -r requirements.txt"
    ) from exc

# Approximate demonstration coordinates, not verified official transit stops.
STOP_COORDS = {
    "Bole": (8.995, 38.787),
    "Megenagna": (9.022, 38.798),
    "Piassa": (9.035, 38.752),
    "Mexico": (9.012, 38.746),
    "Merkato": (9.030, 38.731),
    "Kazanchis": (9.018, 38.766),
    "Sar Bet": (8.999, 38.740),
    "CMC": (9.035, 38.817),
    "Tor Hailoch": (9.010, 38.720),
}

class AddisMapView(tk.Frame):
    def __init__(self, parent, database, simulator):
        super().__init__(parent, bg="#F7FAFD")
        self.database = database
        self.simulator = simulator
        self.vehicle_markers = []

        self.map_widget = tkintermapview.TkinterMapView(self, corner_radius=8)
        self.map_widget.pack(fill="both", expand=True)
        self.map_widget.set_position(9.022, 38.752)
        self.map_widget.set_zoom(12)

        # Esri World Imagery satellite tiles are the default layer.
        self.layer = "satellite"
        self.map_widget.set_tile_server(
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            max_zoom=19,
        )
        self.layer_button = tk.Button(self, text="Switch to street map", command=self.toggle_layer,
                                      bg="#14263D", fg="white", relief="flat",
                                      font=("Segoe UI", 9, "bold"), padx=10, pady=7)
        self.layer_button.place(relx=1.0, rely=0.0, anchor="ne", x=-12, y=12)
        self._draw_demo_network()
        self._create_vehicle_markers()

        attribution = tk.Label(
            self,
            text="© OpenStreetMap contributors  |  Demo stop locations and vehicle positions are approximate",
            bg="#FFFFFF",
            fg="#526579",
            font=("Segoe UI", 8),
            anchor="e",
            padx=8,
            pady=4,
        )
        attribution.place(relx=1.0, rely=1.0, anchor="se")

    def toggle_layer(self):
        if self.layer == "satellite":
            self.layer = "street"
            self.map_widget.set_tile_server("https://a.tile.openstreetmap.org/{z}/{x}/{y}.png", max_zoom=19)
            self.layer_button.configure(text="Switch to satellite")
        else:
            self.layer = "satellite"
            self.map_widget.set_tile_server("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", max_zoom=19)
            self.layer_button.configure(text="Switch to street map")

    def _draw_demo_network(self):
        # Draw each route in its own color, following that route's stop order.
        palette = ["#3478F6", "#159783", "#D18B25", "#8065C7", "#D45B72", "#238AAB"]
        routes = self.database.get_routes()
        for index, route in enumerate(routes):
            points = [STOP_COORDS[name] for name in route["stops"] if name in STOP_COORDS]
            if len(points) >= 2:
                self.map_widget.set_path(points, color=palette[index % len(palette)], width=4)
        for stop in self.database.get_stops():
            coords = STOP_COORDS.get(stop)
            if coords:
                self.map_widget.set_marker(coords[0], coords[1], text=stop)
        # Compact route legend stays inside the map frame.
        legend = tk.Frame(self, bg="#FFFFFF", padx=8, pady=6)
        legend.place(relx=0.0, rely=0.0, anchor="nw")
        tk.Label(legend, text="GTFS ROUTES", bg="#FFFFFF", fg="#526579",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        for index, route in enumerate(routes[:6]):
            tk.Label(legend, text="●  " + route["name"],
                     bg="#FFFFFF", fg=palette[index % len(palette)],
                     font=("Segoe UI", 8)).pack(anchor="w")
    def _create_vehicle_markers(self):
        routes = self.database.get_routes()
        route_stops = routes[0]["stops"] if routes else []
        self.vehicle_path = [
            STOP_COORDS[s] for s in route_stops if s in STOP_COORDS
        ]

        for vehicle in self.simulator.vehicles:
            position = self._position_for(vehicle.get("position", 0))
            marker = self.map_widget.set_marker(
                position[0], position[1],
                text=vehicle.get("name", "Demo vehicle"),
            )
            self.vehicle_markers.append(marker)

    def _position_for(self, fraction):
        if not self.vehicle_path:
            return (9.022, 38.752)
        if len(self.vehicle_path) == 1:
            return self.vehicle_path[0]

        fraction = max(0.0, min(0.9999, float(fraction)))
        scaled = fraction * (len(self.vehicle_path) - 1)
        index = int(scaled)
        part = scaled - index
        a = self.vehicle_path[index]
        b = self.vehicle_path[index + 1]
        return (
            a[0] + (b[0] - a[0]) * part,
            a[1] + (b[1] - a[1]) * part,
        )

    def refresh_positions(self):
        for marker, vehicle in zip(self.vehicle_markers, self.simulator.vehicles):
            lat, lon = self._position_for(vehicle.get("position", 0))
            marker.set_position(lat, lon)
