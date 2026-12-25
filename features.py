"""EthioMove feature pages: saved trips, stop intelligence, alerts, feedback and quality checks."""
import json
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk

class FeatureStore:
    def __init__(self, path, user_key):
        self.path = str(path)
        self.user_key = str(user_key or "guest")
        with sqlite3.connect(self.path) as con:
            con.execute("""CREATE TABLE IF NOT EXISTS em_saved_journeys(
                id INTEGER PRIMARY KEY AUTOINCREMENT, user_key TEXT NOT NULL,
                origin TEXT NOT NULL, destination TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
            con.execute("""CREATE TABLE IF NOT EXISTS em_preferences(
                user_key TEXT PRIMARY KEY, theme TEXT DEFAULT 'light',
                language TEXT DEFAULT 'English', font_scale INTEGER DEFAULT 10)""")
            con.execute("""CREATE TABLE IF NOT EXISTS em_alerts(
                id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
                body TEXT NOT NULL, severity TEXT DEFAULT 'Info',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
            con.execute("""CREATE TABLE IF NOT EXISTS em_feedback(
                id INTEGER PRIMARY KEY AUTOINCREMENT, user_key TEXT NOT NULL,
                rating INTEGER NOT NULL, category TEXT NOT NULL, comments TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
            count = con.execute("SELECT COUNT(*) FROM em_alerts").fetchone()[0]
            if not count:
                con.executemany("INSERT INTO em_alerts(title,body,severity) VALUES(?,?,?)", [
                    ("GTFS network information", "Route and stop information comes from the packaged project feed.", "Info"),
                    ("Vehicle simulation notice", "Vehicle locations and passenger levels are simulated, not live GPS or sensor readings.", "Notice"),
                    ("Fare information", "Displayed fare values are indicative project data and may differ from operator tariffs.", "Info")
                ])

    def save_trip(self, origin, destination):
        with sqlite3.connect(self.path) as con:
            con.execute("INSERT INTO em_saved_journeys(user_key,origin,destination) VALUES(?,?,?)",
                        (self.user_key, origin, destination))

    def trips(self):
        with sqlite3.connect(self.path) as con:
            return con.execute("SELECT id,origin,destination,created_at FROM em_saved_journeys WHERE user_key=? ORDER BY id DESC",
                               (self.user_key,)).fetchall()

    def delete_trip(self, trip_id):
        with sqlite3.connect(self.path) as con:
            con.execute("DELETE FROM em_saved_journeys WHERE id=? AND user_key=?", (trip_id,self.user_key))

    def preferences(self):
        with sqlite3.connect(self.path) as con:
            row = con.execute("SELECT theme,language,font_scale FROM em_preferences WHERE user_key=?",
                              (self.user_key,)).fetchone()
            return {"theme":row[0],"language":row[1],"font_scale":row[2]} if row else {
                "theme":"light","language":"English","font_scale":10}

    def save_preferences(self, theme, language, font_scale):
        with sqlite3.connect(self.path) as con:
            con.execute("""INSERT INTO em_preferences(user_key,theme,language,font_scale) VALUES(?,?,?,?)
                ON CONFLICT(user_key) DO UPDATE SET theme=excluded.theme,language=excluded.language,font_scale=excluded.font_scale""",
                (self.user_key,theme,language,int(font_scale)))

    def alerts(self):
        with sqlite3.connect(self.path) as con:
            return con.execute("SELECT title,body,severity,created_at FROM em_alerts ORDER BY id DESC").fetchall()

    def add_alert(self, title, body, severity):
        with sqlite3.connect(self.path) as con:
            con.execute("INSERT INTO em_alerts(title,body,severity) VALUES(?,?,?)",
                        (title,body,severity))

    def feedback(self, rating, category, comments):
        with sqlite3.connect(self.path) as con:
            con.execute("INSERT INTO em_feedback(user_key,rating,category,comments) VALUES(?,?,?,?)",
                        (self.user_key,int(rating),category,comments))


class FeaturePages:
    """Mixin for additive pages; existing journey and data engines remain the source of truth."""
    def init_feature_pages(self):
        self.feature_store = FeatureStore(self.db.path, self.user.get("username") or self.user.get("full_name"))

    def tr(self, value):
        if self.feature_store.preferences().get("language") != "አማርኛ":
            return value
        translations = {
            "Overview":"አጠቃላይ እይታ", "Live map":"የቀጥታ ካርታ", "Plan a trip":"ጉዞ እቅድ",
            "Compare journeys":"ጉዞዎችን አወዳድር", "Stops":"ማቆሚያዎች", "Routes":"መስመሮች",
            "Fleet":"የአውቶቡስ ስብስብ", "Fares":"ዋጋዎች", "Saved journeys":"የተቀመጡ ጉዞዎች",
            "Assistant":"ረዳት", "Analytics":"ትንታኔ", "Advanced analytics":"የላቀ ትንታኔ",
            "Service alerts":"የአገልግሎት ማስታወቂያዎች", "Settings":"ቅንብሮች",
            "Feedback":"አስተያየት", "Data quality":"የውሂብ ጥራት", "Manage data":"ውሂብ አስተዳድር",
            "Compare journeys":"ጉዞዎችን አወዳድር",
            "Compare the same trip by travel time, fare and number of transfers.":"ተመሳሳይ ጉዞን በጊዜ፣ በዋጋ እና በቀያይር ብዛት ያወዳድሩ።",
            "Stop directory":"የማቆሚያ ዝርዝር",
            "Select a stop to see routes serving it and adjacent stops.":"የሚያገለግሉትን መስመሮችና አጎራባች ማቆሚያዎችን ለማየት ማቆሚያ ይምረጡ።",
            "Your saved origin and destination pairs are stored locally on this device.":"የተቀመጡ የመነሻና መድረሻ ጥንዶች በዚህ መሣሪያ ላይ ይቀመጣሉ።",
            "Network structure and route coverage indicators from the local dataset.":"ከአካባቢያዊ ውሂብ የኔትወርክ መዋቅርና የመስመር ሽፋን መለኪያዎች።",
            "Network notices are local project announcements, not a live operator alert feed.":"የኔትወርክ ማስታወቂያዎች የፕሮጀክቱ መልዕክቶች ናቸው፤ የኦፕሬተር ቀጥታ ማስጠንቀቂያ አይደሉም።",
            "Choose your preferred theme, language and interface text size.":"የገጽታ፣ ቋንቋ እና የጽሑፍ መጠን ምርጫዎን ይምረጡ።",
            "Share a suggestion or report a data issue. Feedback is stored locally.":"ሐሳብ ያጋሩ ወይም የውሂብ ችግር ያሳውቁ። አስተያየቱ በአካባቢው ይቀመጣል።",
            "A local consistency check of route directions, stop references and geometry.":"የመስመር አቅጣጫዎችን፣ ማቆሚያ ማጣቀሻዎችን እና ጂኦሜትሪን የሚመረምር የአካባቢ ማረጋገጫ።"
        }
        return translations.get(value, value)

    def _feature_heading(self, title, subtitle):
        self.heading(title, subtitle)

    def compare_page(self):
        self.heading("Compare journeys", "Compare the 20 best calculated options by time, indicative fare, transfers and route strengths.")
        stops = self.db.get_stops()
        panel = self.panel(self.area, "Journey comparison",
                           "Choose an origin and destination. Search runs in the background to keep the app responsive.")
        panel.pack(fill="x", pady=(0, 12))
        form = tk.Frame(panel, bg="white")
        form.pack(fill="x", padx=16, pady=14)
        origin = tk.StringVar(value=stops[0] if stops else "")
        destination = tk.StringVar(value=stops[-1] if len(stops) > 1 else "")
        tk.Label(form, text="FROM", bg="white", fg="#738397").grid(row=0, column=0, sticky="w")
        tk.Label(form, text="TO", bg="white", fg="#738397").grid(row=0, column=1, sticky="w")
        ttk.Combobox(form, textvariable=origin, values=stops, state="readonly").grid(
            row=1, column=0, sticky="ew", padx=(0, 10))
        ttk.Combobox(form, textvariable=destination, values=stops, state="readonly").grid(
            row=1, column=1, sticky="ew", padx=(0, 10))
        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=1)
        results = tk.Frame(self.area, bg="#F5F7FB")
        results.pack(fill="both", expand=True)

        def run():
            import queue
            start, end = origin.get(), destination.get()
            for child in results.winfo_children():
                child.destroy()
            tk.Label(results, text="Comparing journeys…", bg="#F5F7FB",
                     fg="#738397").pack(anchor="w", pady=12)

            result_queue = queue.Queue(maxsize=1)

            def worker():
                try:
                    result_queue.put((self.journeys.search(start, end), None))
                except Exception as exc:
                    result_queue.put(([], str(exc)))

            def poll_result():
                try:
                    found, error = result_queue.get_nowait()
                except queue.Empty:
                    if self.active and self.root.winfo_exists():
                        self.root.after(80, poll_result)
                    return

                def display():
                    if not self.active or self.page != "Compare journeys" or not results.winfo_exists():
                        return
                    if origin.get() != start or destination.get() != end:
                        return
                    for child in results.winfo_children():
                        child.destroy()
                    if error:
                        tk.Label(results, text="Journey comparison failed: " + error,
                                 bg="#F5F7FB", fg="#B54747").pack(anchor="w")
                        return
                    if not found:
                        tk.Label(results, text="No journey options were found for this stop pair.",
                                 bg="#F5F7FB", fg="#738397").pack(anchor="w")
                        return
                    best_time = min(found, key=lambda x: x["minutes"])
                    best_fare = min(found, key=lambda x: x["fare"])
                    best_transfers = min(found, key=lambda x: (x["transfers"], x["minutes"]))
                    best_distance = min(found, key=lambda x: sum(float(l.get("distance_km", 0)) for l in x["legs"]))
                    summary = tk.Frame(results, bg="#F5F7FB")
                    summary.pack(fill="x", pady=(0, 8))
                    for label, item in [("FASTEST", best_time), ("LOWEST INDICATIVE FARE", best_fare),
                                        ("FEWEST TRANSFERS", best_transfers), ("SHORTEST DISTANCE", best_distance)]:
                        card = self.panel(summary, label)
                        card.pack(side="left", fill="both", expand=True, padx=(0, 6))
                        tk.Label(card, text=f'{item["minutes"]} min', bg="white", fg="#159783",
                                 font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=10, pady=(8, 0))
                        tk.Label(card, text=f'{item["fare"]:.2f} ETB estimate', bg="white",
                                 fg="#738397", font=("Segoe UI", 8)).pack(anchor="w", padx=10, pady=(0, 8))
                    frame, tree = self.tree(results, ("rank", "minutes", "fare", "transfers", "distance", "strength", "route"),
                        ("#", "EST. MIN", "ETB EST.", "TRANSFERS", "KM", "BEST THING", "ROUTE / DIRECTIONS"))
                    frame.pack(fill="both", expand=True)
                    for col, width in [("rank",45),("minutes",80),("fare",90),("transfers",80),
                                       ("distance",80),("strength",200),("route",450)]:
                        tree.column(col, width=width)
                    for number, item in enumerate(found, 1):
                        km = sum(float(leg.get("distance_km", 0)) for leg in item["legs"])
                        strengths = []
                        if item is best_time: strengths.append("Fastest")
                        if item is best_fare: strengths.append("Lowest fare estimate")
                        if item is best_transfers: strengths.append("Fewest transfers")
                        if item is best_distance: strengths.append("Shortest")
                        if not strengths: strengths.append("Alternative")
                        tree.insert("", "end", values=(number, item["minutes"], f'{item["fare"]:.2f}',
                            item["transfers"], f"{km:.2f}", " · ".join(strengths),
                            " → ".join(leg["route"] for leg in item["legs"])))
                    ttk.Button(results, text="Save this origin and destination",
                        command=lambda: self._save_trip(start, end)).pack(anchor="w", pady=8)
                display()

            import threading
            threading.Thread(target=worker, daemon=True).start()
            self.root.after(80, poll_result)

        ttk.Button(form, text="Compare options", command=run).grid(row=1, column=2, padx=4)
        run()

    def _save_trip(self, origin, destination):
        try:
            self.feature_store.save_trip(origin,destination)
            messagebox.showinfo("Saved journey","This journey is now in Saved journeys.",parent=self.root)
        except Exception as exc:
            messagebox.showerror("Could not save",str(exc),parent=self.root)

    def stops_page(self):
        all_stops=sorted(self.db.get_stops(),key=str.casefold)
        self.heading("Stop directory",f"All {len(all_stops)} unique stop names in the currently imported route-stop data.")
        panel=self.panel(self.area,"Complete stop list","Search to filter. Select a stop to see serving routes and adjacent stops.");panel.pack(fill="both",expand=True)
        search=tk.StringVar();top=tk.Frame(panel,bg="white");top.pack(fill="x",padx=14,pady=10)
        tk.Label(top,text="SEARCH STOPS",bg="white",fg="#738397").pack(side="left");entry=ttk.Entry(top,textvariable=search);entry.pack(side="left",fill="x",expand=True,padx=10)
        count=tk.Label(top,text="",bg="white",fg="#738397");count.pack(side="right")
        body=tk.Frame(panel,bg="white");body.pack(fill="both",expand=True,padx=12,pady=(0,12))
        left=tk.Frame(body,bg="white");left.pack(side="left",fill="both",expand=False)
        listing=tk.Listbox(left,width=42,height=24,exportselection=False,font=("Segoe UI",9),bd=0,highlightthickness=1,highlightbackground="#E3EAF2",selectbackground="#2563EB")
        sy=ttk.Scrollbar(left,orient="vertical",command=listing.yview);listing.configure(yscrollcommand=sy.set);listing.pack(side="left",fill="both",expand=True);sy.pack(side="right",fill="y")
        right=tk.Frame(body,bg="white");right.pack(side="left",fill="both",expand=True,padx=(14,0))
        details=tk.Text(right,wrap="word",font=("Segoe UI",10),bg="#FAFCFE",bd=0,padx=15,pady=14)
        dy=ttk.Scrollbar(right,orient="vertical",command=details.yview);details.configure(yscrollcommand=dy.set);details.pack(side="left",fill="both",expand=True);dy.pack(side="right",fill="y")
        routes=self.db.get_routes()
        def show(event=None):
            selected=listing.curselection()
            if not selected:return
            name=listing.get(selected[0]);serving=[];neighbors=[]
            for route in routes:
                if name in route["stops"]:
                    serving.append(route["name"]);idx=route["stops"].index(name);neighbors.extend(route["stops"][max(0,idx-1):idx]+route["stops"][idx+1:idx+2])
            details.configure(state="normal");details.delete("1.0","end");details.insert("end",name+"\n\nRoutes serving this stop\n")
            details.insert("end",("\n".join("• "+x for x in sorted(set(serving))) or "No route association found.")+"\n\n")
            details.insert("end","Adjacent stops in route sequences\n"+(", ".join(dict.fromkeys(neighbors)) or "No adjacent stop data."));details.configure(state="disabled")
        def populate(*_):
            q=search.get().strip().casefold();items=[s for s in all_stops if q in s.casefold()];listing.delete(0,"end")
            for name in items:listing.insert("end",name)
            count.configure(text=f"{len(items)} / {len(all_stops)}")
            if items:listing.selection_set(0);show()
        listing.bind("<<ListboxSelect>>",show);search.trace_add("write",populate);populate()

    def saved_journeys_page(self):
        self.heading("Saved journeys","Your saved origin and destination pairs are stored locally on this device.")
        frame=self.panel(self.area,"Your journeys"); frame.pack(fill="both",expand=True)
        rows=self.feature_store.trips()
        if not rows:
            tk.Label(frame,text="No saved journeys yet. Use Compare journeys to save a trip.",bg="white",fg="#738397",
                     font=("Segoe UI",11)).pack(anchor="w",padx=18,pady=20)
        for trip_id,origin,destination,created in rows:
            row=tk.Frame(frame,bg="white"); row.pack(fill="x",padx=14,pady=7)
            tk.Label(row,text=origin+"  →  "+destination,bg="white",fg="#192D45",
                     font=("Segoe UI",11,"bold")).pack(side="left")
            ttk.Button(row,text="Remove",command=lambda i=trip_id:self._remove_saved_trip(i)).pack(side="right")
            tk.Label(row,text=created,bg="white",fg="#738397",font=("Segoe UI",8)).pack(side="right",padx=12)
    def _remove_saved_trip(self, trip_id):
        self.feature_store.delete_trip(trip_id)
        self.show_page("Saved journeys")

    def enhanced_fleet_page(self):
        self.heading("Fleet intelligence","Route progress, next stop and simulated occupancy for each demo vehicle.")
        toolbar=tk.Frame(self.area,bg="#F3F6FA");toolbar.pack(fill="x",pady=(0,8))
        ttk.Button(toolbar,text="Refresh fleet",command=lambda:self.show_page("Fleet")).pack(side="left")
        visible_vehicles=[v for v in self.sim.vehicles if v.get("status","Active") != "Inactive"]
        tk.Label(toolbar,text=str(len(visible_vehicles))+" active / "+str(len(self.sim.vehicles))+" total · simulated fleet",bg="#F3F6FA",fg="#738397",font=("Segoe UI",9)).pack(side="left",padx=10)
        routes={r["name"]:r for r in self.db.get_routes()}
        fleet_rows=self.sim.vehicles if self.user.get("role")=="admin" else visible_vehicles
        for vehicle in fleet_rows:
            route=routes.get(vehicle.get("route"))
            card=self.panel(self.area,vehicle.get("name","Vehicle")); card.pack(fill="x",pady=5)
            status=vehicle.get("status","Active")
            tk.Label(card,text="STATUS · "+status.upper(),bg="white",fg=("#159783" if status!="Inactive" else "#B54747"),
                     font=("Segoe UI",9,"bold")).pack(anchor="w",padx=16,pady=(2,4))
            if self.user.get("role")=="admin":
                action=("Deactivate bus" if status!="Inactive" else "Activate bus")
                ttk.Button(card,text=action,command=lambda n=vehicle.get("name"),a=(status=="Inactive"):self._set_bus_active(n,a)).pack(anchor="e",padx=14,pady=(0,8))
            if not route:
                tk.Label(card,text="No route is assigned to this vehicle.",bg="white",fg="#738397").pack(anchor="w",padx=16,pady=12)
                continue
            stops=route["stops"]; progress=max(0.0,min(0.999,float(vehicle.get("position",0))))
            idx=min(len(stops)-1,int(progress*len(stops)))
            next_stop=stops[min(idx+1,len(stops)-1)]
            tk.Label(card,text=route["name"],bg="white",fg="#192D45",font=("Segoe UI",11,"bold")).pack(anchor="w",padx=16,pady=(12,3))
            tk.Label(card,text="NEXT STOP  ·  "+next_stop,bg="white",fg="#159783",font=("Segoe UI",10,"bold")).pack(anchor="w",padx=16,pady=3)
            tk.Label(card,text="Progress {:.0%}   ·   {} km route   ·   Occupancy {}% ({})".format(
                progress,route.get("distance_km",0),vehicle.get("occupancy",0),vehicle.get("capacity_level","Unknown")),
                bg="white",fg="#738397",font=("Segoe UI",9)).pack(anchor="w",padx=16,pady=(2,12))
        tk.Label(self.area,text="Simulation only — no live GPS or passenger sensor feed is connected.",
                 bg="#F5F7FB",fg="#A66B14",font=("Segoe UI",9,"bold")).pack(anchor="w",pady=10)

    def _set_bus_active(self, name, active):
        if self.user.get("role") != "admin":
            messagebox.showerror("Access denied","Only administrators can change bus status.",parent=self.root)
            return
        try:
            self.db.set_vehicle_active(name, active)
            self.sim=__import__("gps_simulator").VehicleSimulator(self.db.get_vehicles())
            from mobility import CapacityDemo
            self.capacity=CapacityDemo(self.sim.vehicles)
            self._audit("Activate bus" if active else "Deactivate bus",name)
            self.show_page("Fleet")
        except Exception as exc:
            messagebox.showerror("Bus status",str(exc),parent=self.root)

    def arrivals_page(self):
        self.heading("Bus arrivals","Estimated arrivals from the local simulator. These are not live operator predictions.")
        routes={r["name"]:r for r in self.db.get_routes()}
        active=[v for v in self.sim.vehicles if v.get("status","Active")!="Inactive"]
        panel=self.panel(self.area,"Active buses","Arrival times are calculated from route progress and average route time.")
        panel.pack(fill="both",expand=True)
        frame,tree=self.tree(panel,("bus","route","next","minutes","status"),
                             ("BUS","ROUTE","NEXT STOP","EST. MIN","DATA STATUS"))
        frame.pack(fill="both",expand=True,padx=12,pady=12)
        for v in active:
            route=routes.get(v.get("route"))
            if not route or not route.get("stops"): continue
            stops=route["stops"]; progress=max(0,min(.999,float(v.get("position",0))))
            idx=min(len(stops)-1,int(progress*len(stops)))
            remaining=max(1,round((1-progress)*float(route.get("minutes",0))))
            tree.insert("","end",values=(v.get("name"),route["name"],stops[min(idx+1,len(stops)-1)],
                                         str(remaining)+" min","SIMULATED"))
        if not active:
            tk.Label(panel,text="There are currently no active buses.",bg="white",fg="#738397").pack(anchor="w",padx=18,pady=12)

    def advanced_analytics_page(self):
        self.heading("Advanced analytics","Network structure and route coverage indicators from the local dataset.")
        routes=self.db.get_routes(); stops=self.db.get_stops()
        usage={s:sum(1 for r in routes if s in r["stops"]) for s in stops}
        cards=tk.Frame(self.area,bg="#F5F7FB"); cards.pack(fill="x",pady=(0,12))
        metrics=[("ROUTE DIRECTIONS",len(routes)),("UNIQUE STOPS",len(stops)),
                 ("ROUTE-STOP LINKS",sum(len(r["stops"]) for r in routes)),
                 ("AVERAGE STOPS / ROUTE",round(sum(len(r["stops"]) for r in routes)/len(routes),1) if routes else 0)]
        for i,(label,value) in enumerate(metrics):
            c=tk.Frame(cards,bg="white",highlightthickness=1,highlightbackground="#E3EAF2",padx=14,pady=12)
            tk.Label(c,text=label,bg="white",fg="#738397",font=("Segoe UI",8,"bold")).pack(anchor="w")
            tk.Label(c,text=str(value),bg="white",fg="#2563EB",font=("Segoe UI",20,"bold")).pack(anchor="w",pady=4)
            c.grid(row=0,column=i,sticky="nsew",padx=(0,8)); cards.grid_columnconfigure(i,weight=1)
        panel=self.panel(self.area,"Most-served stops","Count of route directions containing each stop.")
        panel.pack(fill="x")
        for name,count in sorted(usage.items(),key=lambda x:(-x[1],x[0]))[:15]:
            row=tk.Frame(panel,bg="white"); row.pack(fill="x",padx=16,pady=4)
            tk.Label(row,text=name,bg="white",fg="#192D45").pack(side="left")
            tk.Label(row,text=str(count)+" routes",bg="white",fg="#159783",font=("Segoe UI",9,"bold")).pack(side="right")
        lengths=sorted(routes,key=lambda r:r.get("distance_km",0))
        if lengths:
            tk.Label(self.area,text="Shortest: {} ({:.2f} km)   ·   Longest: {} ({:.2f} km)".format(
                lengths[0]["name"],lengths[0].get("distance_km",0),lengths[-1]["name"],lengths[-1].get("distance_km",0)),
                bg="#F5F7FB",fg="#526579",font=("Segoe UI",9,"bold")).pack(anchor="w",pady=12)

    def alerts_page(self):
        self.heading("Service alerts","Network notices are local project announcements, not a live operator alert feed.")
        panel=self.panel(self.area,"Current notices"); panel.pack(fill="both",expand=True)
        for title,body,severity,created in self.feature_store.alerts():
            row=tk.Frame(panel,bg="white",highlightthickness=1,highlightbackground="#E3EAF2")
            row.pack(fill="x",padx=14,pady=6)
            tk.Label(row,text=severity.upper(),bg="#EAF2FF",fg="#2563EB",font=("Segoe UI",8,"bold"),padx=8,pady=5).pack(anchor="w",padx=12,pady=(10,2))
            tk.Label(row,text=title,bg="white",fg="#192D45",font=("Segoe UI",11,"bold")).pack(anchor="w",padx=12)
            tk.Label(row,text=body,bg="white",fg="#738397",font=("Segoe UI",9),wraplength=850,justify="left").pack(anchor="w",padx=12,pady=(3,8))
            tk.Label(row,text=created,bg="white",fg="#8B9AAC",font=("Segoe UI",8)).pack(anchor="e",padx=12,pady=(0,8))
        if self.user.get("role")=="admin":
            ttk.Button(panel,text="＋ Publish local notice",command=self._new_alert).pack(anchor="w",padx=14,pady=12)
    def _new_alert(self):
        win=ctk.CTkToplevel(self.root); win.title("Publish service notice"); win.geometry("480x360")
        title=ctk.CTkEntry(win,placeholder_text="Notice title"); title.pack(fill="x",padx=20,pady=(22,8))
        body=ctk.CTkTextbox(win,height=150); body.pack(fill="both",expand=True,padx=20,pady=8)
        severity=ctk.StringVar(value="Info")
        ttk.Combobox(win,textvariable=severity,values=["Info","Notice","Disruption"],state="readonly").pack(anchor="w",padx=20,pady=5)
        def save():
            if not title.get().strip() or not body.get("1.0","end").strip():
                messagebox.showwarning("Missing details","Enter a title and message.",parent=win); return
            self.feature_store.add_alert(title.get().strip(),body.get("1.0","end").strip(),severity.get())
            win.destroy(); self.show_page("Alerts")
        ttk.Button(win,text="Publish notice",command=save).pack(pady=12)

    def settings_page(self):
        self.heading("Personalization","Choose your preferred theme, language and interface text size.")
        prefs=self.feature_store.preferences()
        panel=self.panel(self.area,"Display preferences"); panel.pack(fill="x")
        theme=tk.StringVar(value=prefs["theme"]); language=tk.StringVar(value=prefs["language"])
        scale=tk.IntVar(value=prefs["font_scale"])
        for label,var,values in [("Appearance",theme,["light","dark","system"]),("Language",language,["English","አማርኛ"])]:
            row=tk.Frame(panel,bg="white"); row.pack(fill="x",padx=18,pady=12)
            tk.Label(row,text=label,bg="white",fg="#192D45",font=("Segoe UI",10,"bold")).pack(side="left")
            ttk.Combobox(row,textvariable=var,values=values,state="readonly",width=18).pack(side="right")
        row=tk.Frame(panel,bg="white"); row.pack(fill="x",padx=18,pady=12)
        tk.Label(row,text="Text size",bg="white",fg="#192D45",font=("Segoe UI",10,"bold")).pack(side="left")
        tk.Spinbox(row,from_=9,to=14,textvariable=scale,width=6).pack(side="right")
        def save():
            self.feature_store.save_preferences(theme.get(),language.get(),scale.get())
            ctk.set_appearance_mode(theme.get())
            messagebox.showinfo("Preferences saved","Your settings are saved on this device. Reopen a page to refresh its layout.",parent=self.root)
            self.show_page("Settings")
        ttk.Button(panel,text="Save preferences",command=save).pack(anchor="w",padx=18,pady=16)
        tk.Label(self.area,text="Amharic translations cover navigation and key page headings; source GTFS stop and route names remain unchanged.",
                 bg="#F5F7FB",fg="#738397",font=("Segoe UI",9),wraplength=850,justify="left").pack(anchor="w",pady=12)

    def feedback_page(self):
        self.heading("Passenger feedback","Share a suggestion or report a data issue. Feedback is stored locally.")
        panel=self.panel(self.area,"Send feedback"); panel.pack(fill="x")
        rating=tk.IntVar(value=5); category=tk.StringVar(value="Suggestion")
        tk.Label(panel,text="How was your experience?",bg="white",fg="#192D45").pack(anchor="w",padx=18,pady=(16,5))
        ttk.Combobox(panel,textvariable=rating,values=[1,2,3,4,5],state="readonly",width=8).pack(anchor="w",padx=18)
        tk.Label(panel,text="Feedback type",bg="white",fg="#192D45").pack(anchor="w",padx=18,pady=(12,4))
        ttk.Combobox(panel,textvariable=category,values=["Suggestion","Incorrect stop or route","Fare information","App issue","Other"],state="readonly",width=30).pack(anchor="w",padx=18)
        comment=ctk.CTkTextbox(panel,height=130); comment.pack(fill="x",padx=18,pady=12)
        def submit():
            if not comment.get("1.0","end").strip():
                messagebox.showwarning("Add a comment","Please describe your feedback.",parent=self.root); return
            self.feature_store.feedback(rating.get(),category.get(),comment.get("1.0","end").strip())
            messagebox.showinfo("Thank you","Your feedback was saved locally.",parent=self.root)
            comment.delete("1.0","end")
        ttk.Button(panel,text="Submit feedback",command=submit).pack(anchor="w",padx=18,pady=(0,18))

    def data_quality_page(self):
        self.heading("GTFS data quality","A local consistency check of route directions, stop references and geometry.")
        routes=self.db.get_routes(); known={s.casefold() for s in self.db.get_stops()}
        checks=[]
        names=[r["name"].casefold() for r in routes]
        checks.append(("Duplicate route names",len(names)-len(set(names))))
        missing=sum(1 for r in routes for s in r["stops"] if s.casefold() not in known)
        checks.append(("Route stops missing from stop table",missing))
        checks.append(("Routes with fewer than two stops",sum(1 for r in routes if len(r["stops"])<2)))
        checks.append(("Routes without shape geometry",sum(1 for r in routes if not r.get("shape"))))
        checks.append(("Routes with missing route codes",sum(1 for r in routes if not r.get("code"))))
        checks.append(("Routes with zero distance",sum(1 for r in routes if not r.get("distance_km"))))
        checks.append(("Stops not used by any route",sum(1 for s in self.db.get_stops() if not any(s in r["stops"] for r in routes))))
        panel=self.panel(self.area,"Validation results","Zero is the desired result for each consistency check.")
        panel.pack(fill="x")
        for label,count in checks:
            row=tk.Frame(panel,bg="white"); row.pack(fill="x",padx=18,pady=9)
            tk.Label(row,text=label,bg="white",fg="#192D45",font=("Segoe UI",10)).pack(side="left")
            tk.Label(row,text=str(count),bg="white",fg="#159783" if count==0 else "#C07818",
                     font=("Segoe UI",11,"bold")).pack(side="right")
        tk.Label(self.area,text="Geometry and distance checks are diagnostic; a missing shape does not always mean a route is invalid.",
                 bg="#F5F7FB",fg="#738397",font=("Segoe UI",9),wraplength=850).pack(anchor="w",pady=12)
