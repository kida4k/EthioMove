"""EthioMove: Python/Tkinter school-project transport prototype.
All vehicle positions, timings and passenger levels are illustrative demo data.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from routes import STOPS, ROUTES
from gps_simulator import VehicleSimulator

BG = "#f3f6fa"
NAVY = "#17324d"
BLUE = "#2878b5"
GREEN = "#25845a"
MUTED = "#718096"

class EthioMoveApp:
    def __init__(self, root):
        self.root = root
        self.root.title("EthioMove | Smart Transport")
        self.root.geometry("1220x760")
        self.root.minsize(980, 650)
        self.root.configure(bg=BG)
        self.simulator = VehicleSimulator()
        self.active_page = "Dashboard"
        self._style()
        self._shell()
        self.show_page("Dashboard")
        self._animate()

    def _style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Treeview", rowheight=30, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        style.configure("TCombobox", padding=7)

    def _shell(self):
        header = tk.Frame(self.root, bg=NAVY, height=76)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="EthioMove", bg=NAVY, fg="white",
                 font=("Segoe UI", 23, "bold")).pack(side="left", padx=22)
        tk.Label(header, text="SMART PUBLIC TRANSPORT", bg=NAVY, fg="#c9d9e8",
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=8, pady=(12, 0))
        tk.Label(header, text="SCHOOL PROJECT  •  DEMO VERSION", bg=NAVY,
                 fg="#c9d9e8", font=("Segoe UI", 8)).pack(side="right", padx=22)

        warning = tk.Label(self.root,
            text="DEMO DATA ONLY  |  Vehicle locations, waiting times and passenger levels are simulated, not live.",
            bg="#fff1d6", fg="#79520b", font=("Segoe UI", 9, "bold"), pady=8)
        warning.pack(fill="x")

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True)
        self.sidebar = tk.Frame(body, bg="#102a43", width=190)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar, text="MENU", bg="#102a43", fg="#91a9bf",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=20, pady=(22, 12))
        self.nav_buttons = {}
        for name, symbol in [
            ("Dashboard", "▦"), ("Transport Map", "⌖"),
            ("Journey Planner", "⇄"), ("Routes", "☷"),
            ("Vehicles", "▣"), ("Admin", "⚙")
        ]:
            btn = tk.Button(self.sidebar, text=f"  {symbol}   {name}",
                command=lambda page=name: self.show_page(page),
                anchor="w", relief="flat", bd=0, padx=12, pady=12,
                bg="#102a43", fg="#e5edf5", activebackground="#254866",
                activeforeground="white", font=("Segoe UI", 10))
            btn.pack(fill="x", padx=9, pady=2)
            self.nav_buttons[name] = btn
        tk.Label(self.sidebar, text="ETHIOMOVE\nPython + Tkinter",
                 bg="#102a43", fg="#91a9bf", justify="left",
                 font=("Segoe UI", 8)).pack(side="bottom", anchor="w", padx=20, pady=20)

        self.content = tk.Frame(body, bg=BG)
        self.content.pack(side="left", fill="both", expand=True, padx=22, pady=20)
        footer = tk.Label(self.root,
            text="EthioMove student prototype  •  No connection to real vehicles, GPS devices or transport operators",
            bg=BG, fg="#8291a2", font=("Segoe UI", 8), pady=7)
        footer.pack(fill="x", side="bottom")

    def _clear(self):
        for child in self.content.winfo_children():
            child.destroy()

    def _heading(self, title, subtitle):
        tk.Label(self.content, text=title, bg=BG, fg=NAVY,
                 font=("Segoe UI", 20, "bold")).pack(anchor="w")
        tk.Label(self.content, text=subtitle, bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(3, 14))

    def _card(self, parent, title, value, accent=BLUE):
        box = tk.Frame(parent, bg="white", padx=16, pady=13,
                       highlightthickness=1, highlightbackground="#e0e7ef")
        tk.Label(box, text=title.upper(), bg="white", fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(box, text=value, bg="white", fg=accent,
                 font=("Segoe UI", 20, "bold")).pack(anchor="w", pady=(5, 0))
        return box

    def show_page(self, page):
        self.active_page = page
        for name, btn in self.nav_buttons.items():
            btn.configure(bg="#254866" if name == page else "#102a43",
                          fg="white" if name == page else "#e5edf5")
        self._clear()
        if page == "Dashboard":
            self._dashboard()
        elif page == "Transport Map":
            self._map_page()
        elif page == "Journey Planner":
            self._planner()
        elif page == "Routes":
            self._routes_page()
        elif page == "Vehicles":
            self._vehicles_page()
        else:
            self._admin_page()

    def _dashboard(self):
        self._heading("Dashboard", "A quick overview of the EthioMove transport demonstration.")
        metrics = tk.Frame(self.content, bg=BG)
        metrics.pack(fill="x", pady=(0, 16))
        for title, value, color in [
            ("Sample routes", str(len(ROUTES)), BLUE),
            ("Sample stops", str(len(STOPS)), GREEN),
            ("Demo vehicles", str(len(self.simulator.vehicles)), "#9366bd"),
            ("Tracking mode", "SIMULATED", "#bd7b24")
        ]:
            self._card(metrics, title, value, color).pack(side="left", fill="x", expand=True, padx=(0, 10))
        columns = tk.Frame(self.content, bg=BG)
        columns.pack(fill="both", expand=True)
        map_panel = tk.Frame(columns, bg="white", padx=14, pady=12,
                             highlightthickness=1, highlightbackground="#e0e7ef")
        map_panel.pack(side="left", fill="both", expand=True, padx=(0, 12))
        tk.Label(map_panel, text="Vehicle movement overview", bg="white", fg=NAVY,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.dashboard_canvas = tk.Canvas(map_panel, bg="#fbfdff", height=330,
                    highlightthickness=0)
        self.dashboard_canvas.pack(fill="both", expand=True, pady=10)
        self._draw_canvas(self.dashboard_canvas)
        side = tk.Frame(columns, bg=BG, width=245)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        self._card(side, "Next sample arrival", "8 min").pack(fill="x", pady=(0, 10))
        self._card(side, "Passenger level", "Moderate", GREEN).pack(fill="x", pady=(0, 10))
        info = tk.Frame(side, bg="white", padx=14, pady=14)
        info.pack(fill="x")
        tk.Label(info, text="QUICK LINKS", bg="white", fg=NAVY,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 8))
        for label, target in [("Plan a journey", "Journey Planner"),
                              ("Browse routes", "Routes"), ("View vehicles", "Vehicles")]:
            ttk.Button(info, text=label, command=lambda p=target: self.show_page(p)).pack(fill="x", pady=4)

    def _draw_canvas(self, canvas):
        canvas.delete("all")
        w = max(canvas.winfo_width(), 520)
        h = max(canvas.winfo_height(), 300)
        canvas.create_text(14, 12, text="SCHEMATIC DEMO — NOT A GEOGRAPHIC MAP",
                          anchor="nw", fill="#8291a2", font=("Segoe UI", 8, "bold"))
        stops = ["Bole", "Megenagna", "Piassa", "Mexico", "Merkato"]
        y = int(h * .58)
        xs = [int(45 + i * (w - 90) / (len(stops)-1)) for i in range(len(stops))]
        canvas.create_line(xs[0], y, xs[-1], y, fill="#a9bfd1", width=8, capstyle="round")
        for x, stop in zip(xs, stops):
            canvas.create_oval(x-7, y-7, x+7, y+7, fill=BLUE, outline="white", width=2)
            canvas.create_text(x, y+23, text=stop, fill=NAVY, font=("Segoe UI", 8, "bold"))
        for vehicle in self.simulator.vehicles:
            x = int(45 + vehicle["position"] * (w - 90))
            canvas.create_oval(x-10, y-48, x+10, y-28, fill=GREEN, outline="white", width=2)
            canvas.create_text(x, y-60, text=vehicle["name"], fill=GREEN,
                               font=("Segoe UI", 8, "bold"))

    def _map_page(self):
        self._heading("Transport Map", "A simple schematic showing sample stops and moving demo vehicles.")
        panel = tk.Frame(self.content, bg="white", padx=12, pady=12)
        panel.pack(fill="both", expand=True)
        self.map_canvas = tk.Canvas(panel, bg="#fbfdff", highlightthickness=0)
        self.map_canvas.pack(fill="both", expand=True)
        self.map_canvas.bind("<Configure>", lambda _e: self._draw_canvas(self.map_canvas))
        self._draw_canvas(self.map_canvas)

    def _planner(self):
        self._heading("Journey Planner", "Choose two stops to find matching sample routes.")
        panel = tk.Frame(self.content, bg="white", padx=22, pady=20)
        panel.pack(fill="x", anchor="n")
        tk.Label(panel, text="Starting point", bg="white", fg=NAVY,
                 font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w", padx=(0, 18))
        tk.Label(panel, text="Destination", bg="white", fg=NAVY,
                 font=("Segoe UI", 10, "bold")).grid(row=0, column=1, sticky="w")
        self.start_var = tk.StringVar(value=STOPS[0])
        self.end_var = tk.StringVar(value=STOPS[2])
        ttk.Combobox(panel, textvariable=self.start_var, values=STOPS,
                     state="readonly", width=25).grid(row=1, column=0, padx=(0, 18), pady=8)
        ttk.Combobox(panel, textvariable=self.end_var, values=STOPS,
                     state="readonly", width=25).grid(row=1, column=1, pady=8)
        ttk.Button(panel, text="Find routes", command=self._find_routes).grid(row=1, column=2, padx=14)
        self.results = tk.Frame(self.content, bg=BG)
        self.results.pack(fill="both", expand=True, pady=16)
        self._find_routes()

    def _find_routes(self):
        if not hasattr(self, "results") or not self.results.winfo_exists():
            return
        for child in self.results.winfo_children():
            child.destroy()
        start, end = self.start_var.get(), self.end_var.get()
        matches = [r for r in ROUTES if start in r["stops"] and end in r["stops"]
                   and r["stops"].index(start) < r["stops"].index(end)]
        if not matches:
            tk.Label(self.results, text="No sample direct route found. Try another stop pair.",
                     bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w")
            return
        for route in matches:
            card = tk.Frame(self.results, bg="white", padx=16, pady=14,
                            highlightthickness=1, highlightbackground="#e0e7ef")
            card.pack(fill="x", pady=6)
            tk.Label(card, text=route["name"], bg="white", fg=NAVY,
                     font=("Segoe UI", 12, "bold")).pack(anchor="w")
            tk.Label(card, text="  →  ".join(route["stops"]), bg="white",
                     fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=5)
            tk.Label(card, text=f'Illustrative journey: {route["minutes"]} min   •   Sample wait: {route["wait"]} min   •   Passenger level: {route["capacity"]}',
                     bg="white", fg=GREEN, font=("Segoe UI", 9, "bold")).pack(anchor="w")

    def _routes_page(self):
        self._heading("Route Directory", "Sample routes included in this school-project prototype.")
        tree = ttk.Treeview(self.content, columns=("stops", "time", "wait", "capacity"), show="headings")
        for col, label, width in [("stops", "Stops", 420), ("time", "Journey (min)", 120),
                                  ("wait", "Wait (min)", 110), ("capacity", "Passenger level", 150)]:
            tree.heading(col, text=label)
            tree.column(col, width=width, anchor="w")
        for r in ROUTES:
            tree.insert("", "end", values=(" → ".join(r["stops"]), r["minutes"], r["wait"], r["capacity"]))
        tree.pack(fill="x", pady=8)

    def _vehicles_page(self):
        self._heading("Vehicles", "Demo fleet status. These are fictional vehicles and positions.")
        tree = ttk.Treeview(self.content, columns=("route", "position", "status"), show="headings")
        for col, label in [("route", "Demo vehicle"), ("position", "Position on demo line"),
                           ("status", "Tracking status")]:
            tree.heading(col, text=label)
            tree.column(col, width=220, anchor="w")
        for v in self.simulator.vehicles:
            tree.insert("", "end", iid=v["name"], values=(v["name"], f'{v["position"]:.0%}', "Simulated"))
        tree.pack(fill="x", pady=8)
        tk.Label(self.content, text="The demo vehicle positions move automatically while the application is open.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=8)
        self.vehicle_tree = tree

    def _admin_page(self):
        self._heading("Admin Overview", "A basic management overview for the prototype.")
        panel = tk.Frame(self.content, bg="white", padx=20, pady=20)
        panel.pack(fill="x", anchor="n")
        tk.Label(panel, text="Project data summary", bg="white", fg=NAVY,
                 font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 12))
        for line in [f"Sample stops configured: {len(STOPS)}",
                     f"Sample routes configured: {len(ROUTES)}",
                     f"Demo vehicles configured: {len(self.simulator.vehicles)}",
                     "Data storage: Python sample data (no database connected)",
                     "Live tracking: Not connected"]:
            tk.Label(panel, text="•  " + line, bg="white", fg="#43566a",
                     font=("Segoe UI", 10)).pack(anchor="w", pady=5)
        ttk.Button(panel, text="Open route directory",
                   command=lambda: self.show_page("Routes")).pack(anchor="w", pady=(14, 0))

    def _animate(self):
        if self.active_page == "Dashboard" and hasattr(self, "dashboard_canvas"):
            self._draw_canvas(self.dashboard_canvas)
        if self.active_page == "Transport Map" and hasattr(self, "map_canvas"):
            self._draw_canvas(self.map_canvas)
        if self.active_page == "Vehicles" and hasattr(self, "vehicle_tree"):
            for v in self.simulator.vehicles:
                if self.vehicle_tree.exists(v["name"]):
                    self.vehicle_tree.item(v["name"], values=(v["name"], f'{v["position"]:.0%}', "Simulated"))
        self.simulator.advance()
        self.root.after(900, self._animate)


if __name__ == "__main__":
    root = tk.Tk()
    app = EthioMoveApp(root)
    root.mainloop()
