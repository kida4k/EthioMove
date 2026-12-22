"""EthioMove desktop prototype — simulated transport data only."""
import tkinter as tk
from tkinter import ttk, messagebox
from routes import STOPS, ROUTES
from gps_simulator import VehicleSimulator

BG = "#f3f6fa"
NAVY = "#17324d"
BLUE = "#2878b5"
GREEN = "#25845a"

class EthioMoveApp:
    def __init__(self, root):
        self.root = root
        self.root.title("EthioMove | Smart Transport Prototype")
        self.root.geometry("1100x720")
        self.root.minsize(900, 620)
        self.root.configure(bg=BG)
        self.simulator = VehicleSimulator()
        self.route_by_name = {r["name"]: r for r in ROUTES}
        self._build_ui()
        self._refresh_vehicle_map()
        self._update_clock()

    def _build_ui(self):
        header = tk.Frame(self.root, bg=NAVY, height=82)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="EthioMove", bg=NAVY, fg="white",
                 font=("Segoe UI", 23, "bold")).pack(anchor="w", padx=24, pady=(12, 0))
        tk.Label(header, text="Smart Public Transportation Tracking & Scheduling",
                 bg=NAVY, fg="#d8e8f5", font=("Segoe UI", 10)).pack(anchor="w", padx=26)

        notice = tk.Label(self.root,
            text="DEMO MODE  •  Vehicle positions, waiting times and passenger levels are simulated — not live data.",
            bg="#fff1d6", fg="#79520b", font=("Segoe UI", 9, "bold"), pady=8)
        notice.pack(fill="x")

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=18)
        left = tk.Frame(body, bg=BG, width=320)
        left.pack(side="left", fill="y", padx=(0, 16))
        left.pack_propagate(False)
        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="both", expand=True)

        self._section_title(left, "Plan a journey")
        tk.Label(left, text="Starting point", bg=BG, fg=NAVY,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(16, 5))
        self.start_var = tk.StringVar(value=STOPS[0])
        ttk.Combobox(left, textvariable=self.start_var, values=STOPS,
                     state="readonly").pack(fill="x")
        tk.Label(left, text="Destination", bg=BG, fg=NAVY,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(12, 5))
        self.end_var = tk.StringVar(value=STOPS[2])
        ttk.Combobox(left, textvariable=self.end_var, values=STOPS,
                     state="readonly").pack(fill="x")
        ttk.Button(left, text="Find sample routes", command=self._find_routes).pack(fill="x", pady=14)

        self.route_list = tk.Listbox(left, height=7, font=("Segoe UI", 10),
                                     relief="flat", highlightthickness=1,
                                     highlightbackground="#d6dee8")
        self.route_list.pack(fill="x")
        self.route_list.bind("<<ListboxSelect>>", self._select_route)
        self.route_info = tk.Label(left, text="Choose a route to view its demo details.",
                                   bg=BG, fg="#526477", justify="left",
                                   wraplength=285, font=("Segoe UI", 9))
        self.route_info.pack(anchor="w", pady=12)

        self._section_title(right, "Transport overview")
        cards = tk.Frame(right, bg=BG)
        cards.pack(fill="x", pady=(14, 14))
        self.wait_card = self._metric_card(cards, "EST. WAIT", "—")
        self.capacity_card = self._metric_card(cards, "PASSENGER LEVEL", "—")
        self.vehicle_card = self._metric_card(cards, "DEMO VEHICLES", "3")
        self._section_title(right, "Vehicle movement demo")
        self.map_canvas = tk.Canvas(right, bg="white", height=300,
                                    highlightthickness=1, highlightbackground="#d6dee8")
        self.map_canvas.pack(fill="both", expand=True, pady=(10, 8))
        self.map_canvas.bind("<Configure>", lambda _e: self._draw_map())
        self.status_var = tk.StringVar(value="Ready. Select a route to begin.")
        tk.Label(right, textvariable=self.status_var, bg=BG, fg="#526477",
                 font=("Segoe UI", 9)).pack(anchor="w")
        tk.Label(self.root, text="EthioMove student prototype • No real vehicle tracking is connected",
                 bg=BG, fg="#8291a2", font=("Segoe UI", 8)).pack(side="bottom", pady=(0, 10))

        self._find_routes()

    def _section_title(self, parent, text):
        tk.Label(parent, text=text, bg=BG, fg=NAVY,
                 font=("Segoe UI", 15, "bold")).pack(anchor="w")

    def _metric_card(self, parent, label, value):
        frame = tk.Frame(parent, bg="white", padx=14, pady=12,
                         highlightthickness=1, highlightbackground="#e0e7ef")
        frame.pack(side="left", fill="x", expand=True, padx=(0, 8))
        tk.Label(frame, text=label, bg="white", fg="#718096",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        val = tk.Label(frame, text=value, bg="white", fg=BLUE,
                       font=("Segoe UI", 18, "bold"))
        val.pack(anchor="w", pady=(4, 0))
        return val

    def _find_routes(self):
        start, end = self.start_var.get(), self.end_var.get()
        self.route_list.delete(0, tk.END)
        matches = [r for r in ROUTES if start in r["stops"] and end in r["stops"]
                   and r["stops"].index(start) < r["stops"].index(end)]
        if not matches:
            self.route_info.config(text="No sample direct route found. Try another pair of stops.")
            return
        for route in matches:
            self.route_list.insert(tk.END, f'{route["name"]}  •  {route["minutes"]} min')
        self.route_list.selection_set(0)
        self._show_route(matches[0])

    def _select_route(self, _event=None):
        selection = self.route_list.curselection()
        if selection:
            start, end = self.start_var.get(), self.end_var.get()
            matches = [r for r in ROUTES if start in r["stops"] and end in r["stops"]
                       and r["stops"].index(start) < r["stops"].index(end)]
            if selection[0] < len(matches):
                self._show_route(matches[selection[0]])

    def _show_route(self, route):
        self.route_info.config(text=(
            f'Route: {route["name"]}\n'
            f'Stops: {" → ".join(route["stops"])}\n'
            f'Sample journey time: {route["minutes"]} minutes'
        ))
        self.wait_card.config(text=f'{route["wait"]} min')
        self.capacity_card.config(text=route["capacity"])
        self.status_var.set("Showing sample route data. These figures are illustrative only.")
        self._draw_map()

    def _draw_map(self):
        if not hasattr(self, "map_canvas"):
            return
        c = self.map_canvas
        c.delete("all")
        w = max(c.winfo_width(), 500)
        h = max(c.winfo_height(), 260)
        c.create_text(18, 16, text="ILLUSTRATIVE ROUTE MAP — NOT A REAL CITY MAP",
                      anchor="nw", fill="#8291a2", font=("Segoe UI", 8, "bold"))
        route = self._current_route()
        stops = route["stops"] if route else STOPS[:4]
        y = int(h * 0.55)
        xs = [int(55 + i * (w - 110) / max(len(stops)-1, 1)) for i in range(len(stops))]
        if len(xs) > 1:
            c.create_line(xs[0], y, xs[-1], y, fill="#9bb4c9", width=7, capstyle="round")
        for x, name in zip(xs, stops):
            c.create_oval(x-8, y-8, x+8, y+8, fill=BLUE, outline="white", width=2)
            c.create_text(x, y+24, text=name, fill=NAVY, font=("Segoe UI", 8, "bold"))
        for vehicle in self.simulator.vehicles:
            x = int(55 + vehicle["position"] * (w - 110))
            c.create_oval(x-11, y-48, x+11, y-26, fill=GREEN, outline="white", width=2)
            c.create_text(x, y-60, text=vehicle["name"], fill=GREEN,
                          font=("Segoe UI", 8, "bold"))

    def _current_route(self):
        start, end = self.start_var.get(), self.end_var.get()
        matches = [r for r in ROUTES if start in r["stops"] and end in r["stops"]
                   and r["stops"].index(start) < r["stops"].index(end)]
        selection = self.route_list.curselection() if hasattr(self, "route_list") else ()
        return matches[selection[0]] if matches and selection and selection[0] < len(matches) else (matches[0] if matches else None)

    def _refresh_vehicle_map(self):
        self.simulator.advance()
        self._draw_map()
        self.root.after(900, self._refresh_vehicle_map)

    def _update_clock(self):
        self.root.after(1000, self._update_clock)


if __name__ == "__main__":
    root = tk.Tk()
    app = EthioMoveApp(root)
    root.mainloop()
