"""Progressively rendered Addis Ababa GTFS map with cached route geometry."""
import tkinter as tk

try:
    import tkintermapview
except ImportError as exc:
    raise ImportError(
        "The Addis Ababa map needs tkintermapview. Install it with: "
        "py -m pip install -r requirements.txt"
    ) from exc


class AddisMapView(tk.Frame):
    PALETTE = ["#0057D9", "#E65100", "#008A55", "#8E24AA", "#C2185B",
               "#00838F", "#6D4C41", "#3949AB", "#7CB342", "#F9A825"]

    def __init__(self, parent, database, simulator):
        super().__init__(parent, bg="#F7FAFD")
        self.database = database
        self.simulator = simulator
        self.vehicle_markers = {}
        self.vehicle_paths = {}
        self.route_paths = {}
        self.route_lengths = {}
        self.route_metrics_by_path = {}
        self.route_by_name = {}
        self.route_by_code = {}
        self.routes = self.database.get_routes(include_shapes=False)
        for route in self.routes:
            self.route_by_name[route['name']] = route['name']
            self.route_by_code.setdefault(route.get('code') or '', []).append(route['name'])
        self._route_index = 0
        self._legend_index = 0
        self._destroyed = False

        self.map_widget = tkintermapview.TkinterMapView(self, corner_radius=8)
        self.map_widget.pack(fill="both", expand=True)
        self.map_widget.set_position(9.022, 38.752)
        self.map_widget.set_zoom(12)
        self.layer = "street"
        self.map_widget.set_tile_server("https://a.tile.openstreetmap.org/{z}/{x}/{y}.png", max_zoom=19)
        self.layer_button = tk.Button(self, text="Switch to satellite", command=self.toggle_layer,
                                      bg="#14263D", fg="white", relief="flat",
                                      font=("Segoe UI", 9, "bold"), padx=10, pady=7)
        self.layer_button.place(relx=1.0, rely=0.0, anchor="ne", x=-12, y=12)

        self.legend = tk.Frame(self, bg="#FFFFFF", padx=10, pady=8,
                               highlightthickness=1, highlightbackground="#D6E0EA")
        self.legend.place(relx=0.0, rely=0.0, anchor="nw", x=10, y=10)
        tk.Label(self.legend, text=f"BUS ROUTES · {len(self.routes)} DIRECTIONS",
                 bg="#FFFFFF", fg="#26384D", font=("Segoe UI", 8, "bold")).pack(anchor="w")
        search_row = tk.Frame(self.legend, bg="white")
        search_row.pack(fill="x", pady=(5, 4))
        self.route_filter = tk.StringVar()
        self.route_filter.trace_add("write", self._filter_legend)
        tk.Entry(search_row, textvariable=self.route_filter, width=25,
                 font=("Segoe UI", 8), relief="solid", bd=1).pack(fill="x")
        holder = tk.Frame(self.legend, bg="white")
        holder.pack(fill="both", expand=True)
        self.legend_canvas = tk.Canvas(holder, width=235, height=155, bg="white", highlightthickness=0)
        scroll = tk.Scrollbar(holder, orient="vertical", command=self.legend_canvas.yview)
        self.legend_inner = tk.Frame(self.legend_canvas, bg="white")
        self.legend_inner.bind("<Configure>", lambda e: self.legend_canvas.configure(
            scrollregion=self.legend_canvas.bbox("all")))
        self.legend_canvas.create_window((0, 0), window=self.legend_inner, anchor="nw")
        self.legend_canvas.configure(yscrollcommand=scroll.set)
        self.legend_canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        key = tk.Frame(self, bg="white", padx=10, pady=6,
                       highlightthickness=1, highlightbackground="#D6E0EA")
        key.place(relx=1.0, rely=0.0, anchor="ne", x=-12, y=12)
        tk.Label(key, text="●  SIMULATED BUS", fg="#F4B400", bg="white",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        tk.Label(key, text="Bus positions are demonstrations.", fg="#526579", bg="white",
                 font=("Segoe UI", 8)).pack(anchor="w")
        tk.Label(self, text="GTFS 2026 route geometry · Simulated bus movement",
                 bg="#FFFFFF", fg="#526579", font=("Segoe UI", 8),
                 anchor="e", padx=8, pady=4).place(relx=1.0, rely=1.0, anchor="se")

        self._add_legend_batch()
        self.after(1, self._draw_route_batch)
        self._create_vehicle_markers()

    def destroy(self):
        self._destroyed = True
        super().destroy()

    def toggle_layer(self):
        if self.layer == "street":
            self.layer = "satellite"
            self.map_widget.set_tile_server(
                "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
                max_zoom=19)
            self.layer_button.configure(text="Switch to street map")
        else:
            self.layer = "street"
            self.map_widget.set_tile_server("https://a.tile.openstreetmap.org/{z}/{x}/{y}.png", max_zoom=19)
            self.layer_button.configure(text="Switch to satellite")

    def _add_legend_batch(self):
        if self._destroyed:
            return
        end = min(self._legend_index + 12, len(self.routes))
        for index in range(self._legend_index, end):
            route = self.routes[index]
            color = self.PALETTE[index % len(self.PALETTE)]
            row = tk.Frame(self.legend_inner, bg="white")
            row.pack(fill="x", anchor="w", pady=1)
            tk.Label(row, text="●", fg=color, bg="white",
                     font=("Segoe UI", 10, "bold")).pack(side="left")
            tk.Label(row, text=f'{route.get("code") or "—"} · {route["name"]}',
                     fg="#26384D", bg="white", font=("Segoe UI", 8), anchor="w",
                     wraplength=200, justify="left").pack(side="left", padx=(5, 0))
        self._legend_index = end
        if end < len(self.routes):
            self.after(1, self._add_legend_batch)

    def _filter_legend(self, *_):
        if not hasattr(self, "legend_inner") or self._destroyed:
            return
        query = self.route_filter.get().strip().casefold()
        for child in self.legend_inner.winfo_children():
            child.destroy()
        for index, route in enumerate(self.routes):
            label = f'{route.get("code") or "—"} · {route["name"]}'
            if query and query not in label.casefold():
                continue
            row = tk.Frame(self.legend_inner, bg="white")
            row.pack(fill="x", anchor="w", pady=1)
            tk.Label(row, text="●", fg=self.PALETTE[index % len(self.PALETTE)],
                     bg="white", font=("Segoe UI", 10, "bold")).pack(side="left")
            tk.Label(row, text=label, fg="#26384D", bg="white",
                     font=("Segoe UI", 8), anchor="w", wraplength=200,
                     justify="left").pack(side="left", padx=(5, 0))

    def _draw_route_batch(self):
        if self._destroyed:
            return
        end = min(self._route_index + 4, len(self.routes))
        for index in range(self._route_index, end):
            route = self.routes[index]
            raw = self.database.get_route_shape(route["id"])
            points = [(float(p[0]), float(p[1])) for p in raw if len(p) >= 2]
            if len(points) < 2:
                continue
            self.route_paths[route["name"]] = points
            lengths = []
            total = 0.0
            for a, b in zip(points, points[1:]):
                length = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
                lengths.append(length)
                total += length
            self.route_lengths[route['name']] = (lengths, total)
            self.route_metrics_by_path[id(points)] = (lengths, total)
            self.map_widget.set_path(points, color=self.PALETTE[index % len(self.PALETTE)], width=3)
            for vehicle in self.simulator.vehicles:
                if vehicle.get('route') == route['name']:
                    self.vehicle_paths[vehicle.get('name')] = points
                    marker = self.vehicle_markers.get(vehicle.get('name'))
                    if marker:
                        lat, lon = self._position_for(points, vehicle.get('position', 0))
                        marker.set_position(lat, lon)
        self._route_index = end
        if end < len(self.routes):
            self.after(2, self._draw_route_batch)

    def _path_for_vehicle(self, vehicle):
        key = vehicle.get("route", "")
        if key in self.route_paths:
            return self.route_paths[key]
        if key in self.route_by_name:
            return self.route_paths.get(self.route_by_name[key])
        matches = self.route_by_code.get(key, [])
        if len(matches) == 1:
            self.route_by_name[key] = matches[0]
            return self.route_paths.get(matches[0])
        return None

    def _position_for(self, path, fraction):
        if not path:
            return (9.022, 38.752)
        if len(path) == 1:
            return path[0]
        fraction = max(0.0, min(0.9999, float(fraction)))
        lengths, total = self.route_metrics_by_path.get(id(path), ([], 0))
        if not lengths:
            lengths = [((b[0]-a[0])**2 + (b[1]-a[1])**2)**0.5 for a, b in zip(path, path[1:])]
            total = sum(lengths)
        if total <= 0:
            return path[0]
        target = fraction * total
        travelled = 0.0
        for index, length in enumerate(lengths):
            if travelled + length >= target:
                part = (target-travelled) / length if length else 0.0
                a, b = path[index], path[index+1]
                return (a[0] + (b[0]-a[0])*part, a[1] + (b[1]-a[1])*part)
            travelled += length
        return path[-1]

    def _create_vehicle_markers(self):
        for vehicle in self.simulator.vehicles:
            if vehicle.get("status", "Active") == "Inactive":
                continue
            path = self._path_for_vehicle(vehicle)
            self.vehicle_paths[vehicle.get("name")] = path
            position = self._position_for(path, vehicle.get("position", 0))
            self.vehicle_markers[vehicle.get("name")] = self.map_widget.set_marker(
                position[0], position[1], text=vehicle.get("name", "Bus"),
                marker_color_circle="#FFD43B", marker_color_outside="#1C2733",
                text_color="#111827")

    def refresh_positions(self):
        current = {v.get("name"): v for v in self.simulator.vehicles
                   if v.get("status", "Active") != "Inactive"}
        for name, marker in list(self.vehicle_markers.items()):
            if name not in current:
                try:
                    marker.delete()
                except Exception:
                    pass
                self.vehicle_markers.pop(name, None)
                self.vehicle_paths.pop(name, None)
        for name, vehicle in current.items():
            if name not in self.vehicle_markers:
                path = self._path_for_vehicle(vehicle)
                self.vehicle_paths[name] = path
                lat, lon = self._position_for(path, vehicle.get("position", 0))
                self.vehicle_markers[name] = self.map_widget.set_marker(
                    lat, lon, text=name, marker_color_circle="#FFD43B",
                    marker_color_outside="#1C2733", text_color="#111827")
            else:
                lat, lon = self._position_for(self.vehicle_paths.get(name),
                                              vehicle.get("position", 0))
                self.vehicle_markers[name].set_position(lat, lon)
