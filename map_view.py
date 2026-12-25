"""Road-following Addis Ababa bus map using GTFS route geometry."""
import tkinter as tk

try:
    import tkintermapview
except ImportError as exc:
    raise ImportError(
        "The Addis Ababa map needs tkintermapview. Install it with: "
        "py -m pip install -r requirements.txt"
    ) from exc

class AddisMapView(tk.Frame):
    def __init__(self, parent, database, simulator):
        super().__init__(parent, bg="#F7FAFD")
        self.database = database
        self.simulator = simulator
        self.vehicle_markers = {}
        self.vehicle_paths = {}
        self.vehicle_labels = []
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
        self.route_paths = {}
        self._draw_network()
        self._create_vehicle_markers()
        tk.Label(self, text="Route geometry: GTFS 2026 · Vehicle movement: simulated",
                 bg="#FFFFFF", fg="#526579", font=("Segoe UI", 8),
                 anchor="e", padx=8, pady=4).place(relx=1.0, rely=1.0, anchor="se")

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

    def _draw_network(self):
        # A high-contrast palette cycles across every imported route direction.
        palette = ["#0057D9", "#E65100", "#008A55", "#8E24AA", "#C2185B",
                   "#00838F", "#6D4C41", "#3949AB", "#7CB342", "#F9A825"]
        routes=self.database.get_routes()
        for index,route in enumerate(routes):
            raw=route.get("shape") or []
            points=[(float(p[0]),float(p[1])) for p in raw if len(p)>=2]
            if len(points)>=2:
                self.route_paths[route["name"]]=points
                self.map_widget.set_path(points,color=palette[index%len(palette)],width=4)
        legend=tk.Frame(self,bg="#FFFFFF",padx=10,pady=8,highlightthickness=1,highlightbackground="#D6E0EA")
        legend.place(relx=0.0,rely=0.0,anchor="nw",x=10,y=10)
        tk.Label(legend,text=f"BUS ROUTES · {len(routes)} DIRECTIONS",bg="#FFFFFF",fg="#26384D",
                 font=("Segoe UI",8,"bold")).pack(anchor="w")
        canvas=tk.Canvas(legend,width=235,height=180,bg="white",highlightthickness=0)
        scrollbar=tk.Scrollbar(legend,orient="vertical",command=canvas.yview)
        inner=tk.Frame(canvas,bg="white")
        inner.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0,0),window=inner,anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left",fill="y");scrollbar.pack(side="right",fill="y")
        for index,route in enumerate(routes):
            color=palette[index%len(palette)]
            row=tk.Frame(inner,bg="white");row.pack(fill="x",anchor="w",pady=1)
            tk.Label(row,text="●",fg=color,bg="white",font=("Segoe UI",10,"bold")).pack(side="left")
            tk.Label(row,text=f'{route.get("code") or "—"} · {route["name"]}',
                     fg="#26384D",bg="white",font=("Segoe UI",8),anchor="w",wraplength=200,
                     justify="left").pack(side="left",padx=(5,0))
        # Marker key: large yellow circles with dark outlines remain visible over map tiles.
        key=tk.Frame(self,bg="white",padx=10,pady=6,highlightthickness=1,highlightbackground="#D6E0EA")
        key.place(relx=1.0,rely=0.0,anchor="ne",x=-12,y=12)
        tk.Label(key,text="●  SIMULATED BUS",fg="#F4B400",bg="white",
                 font=("Segoe UI",9,"bold")).pack(anchor="w")
        tk.Label(key,text="All bus markers are demo positions.",fg="#526579",bg="white",
                 font=("Segoe UI",8)).pack(anchor="w")
    def _path_for_vehicle(self, vehicle):
        # Vehicle records store the full route name, including direction.
        # Use that unique key first so opposite directions never share a path.
        key = vehicle.get("route", "")
        if key in self.route_paths:
            return self.route_paths[key]
        matches = [r for r in self.database.get_routes()
                   if r.get("code") == key]
        if len(matches) == 1:
            return self.route_paths.get(matches[0]["name"])
        return None

    def _position_for(self, path, fraction):
        if not path:
            return (9.022, 38.752)
        if len(path) == 1:
            return path[0]
        fraction = max(0.0, min(0.9999, float(fraction)))
        # Move at a steady pace along the actual GTFS polyline, not a straight chord.
        lengths = []
        total = 0.0
        for a, b in zip(path, path[1:]):
            length = ((b[0]-a[0])**2 + (b[1]-a[1])**2) ** 0.5
            lengths.append(length)
            total += length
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
            path=self._path_for_vehicle(vehicle)
            self.vehicle_paths[vehicle.get("name")]=path
            position=self._position_for(path,vehicle.get("position",0))
            marker=self.map_widget.set_marker(position[0],position[1],
                text=vehicle.get("name","Bus"),marker_color_circle="#FFD43B",
                marker_color_outside="#1C2733",text_color="#111827")
            self.vehicle_markers[vehicle.get("name")]=marker

    def refresh_positions(self):
        current={v.get("name"):v for v in self.simulator.vehicles
                 if v.get("status", "Active") != "Inactive"}
        for name, marker in list(self.vehicle_markers.items()):
            if name not in current:
                try: marker.delete()
                except Exception: pass
                self.vehicle_markers.pop(name,None)
                self.vehicle_paths.pop(name,None)
        for name, vehicle in current.items():
            if name not in self.vehicle_markers:
                path=self._path_for_vehicle(vehicle)
                self.vehicle_paths[name]=path
                lat,lon=self._position_for(path,vehicle.get("position",0))
                self.vehicle_markers[name]=self.map_widget.set_marker(
                    lat,lon,text=name,marker_color_circle="#FFD43B",
                    marker_color_outside="#1C2733",text_color="#111827")
            else:
                path=self.vehicle_paths.get(name)
                lat, lon = self._position_for(path, vehicle.get("position", 0))
                self.vehicle_markers[name].set_position(lat, lon)
