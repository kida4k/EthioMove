"""Add-on pages for EthioMove."""
import csv, sqlite3, tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime

class AdvancedFeaturePages:
    def _audit(self, action, details):
        if self.user.get("role") != "admin": return
        with sqlite3.connect(self.db.path) as con:
            con.execute("CREATE TABLE IF NOT EXISTS em_admin_audit(id INTEGER PRIMARY KEY AUTOINCREMENT,actor TEXT,action TEXT,details TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
            con.execute("INSERT INTO em_admin_audit(actor,action,details) VALUES(?,?,?)",
                (self.user.get("username") or self.user.get("full_name") or "admin",action,str(details)[:1000]))

    def ai_v2_page(self):
        self.heading("AI assistant 2.0","Context-aware help grounded in EthioMove's local transport data.")
        p=self.panel(self.area,"Ask EthioMove","Online Groq AI needs GROQ_API_KEY; otherwise the built-in offline assistant is used.")
        p.pack(fill="both",expand=True)
        history=tk.Text(p,wrap="word",state="disabled",font=("Segoe UI",10),bg="#FAFCFE",bd=0,padx=14,pady=12)
        history.pack(fill="both",expand=True,padx=10,pady=10)
        row=tk.Frame(p,bg="white");row.pack(fill="x",padx=12,pady=(0,12))
        entry=tk.Entry(row,font=("Segoe UI",10));entry.pack(side="left",fill="x",expand=True,ipady=9,padx=(0,8))
        def add(who,msg):
            history.configure(state="normal");history.insert("end",who+"\n"+msg+"\n\n");history.configure(state="disabled");history.see("end")
        def ask(q=None):
            q=(q if q is not None else entry.get()).strip()
            if not q:return
            entry.delete(0,"end");add("YOU",q)
            answer=self.assistant.answer_api(q)
            if not answer:
                answer=self.assistant.answer_offline(q)
                if self.assistant.last_error:answer+="\n\nOnline AI unavailable: "+self.assistant.last_error
            add("ETHIOMOVE AI",answer)
        for label,prompt in [("Plan a trip","How do I plan a journey with transfers?"),("Explain fares","Explain how to interpret the fare information."),("Data limitations","Which data is simulated and which comes from GTFS?")]:
            ttk.Button(row,text=label,command=lambda q=prompt:ask(q)).pack(side="left",padx=3)
        ttk.Button(row,text="Send",command=ask).pack(side="right");entry.bind("<Return>",lambda e:ask())
        add("ETHIOMOVE AI","Ask about routes, transfers, stops, fares, app workflows or data limitations. I will not invent live arrival times.")

    def route_editor_page(self):
        self.heading("Interactive route editor","Reorder, add or remove stops in a route sequence. Administrator access required.")
        if self.user.get("role")!="admin":
            tk.Label(self.area,text="Administrator access is required.",bg="#F3F6FA",fg="#B54747").pack(anchor="w");return
        p=self.panel(self.area,"Route sequence editor");p.pack(fill="both",expand=True)
        routes=self.db.get_routes(); rv=tk.StringVar(value=routes[0]["name"] if routes else "")
        combo=ttk.Combobox(p,textvariable=rv,values=[r["name"] for r in routes],state="readonly");combo.pack(fill="x",padx=15,pady=12)
        lb=tk.Listbox(p,height=17,exportselection=False,font=("Segoe UI",10),selectbackground="#2563EB");lb.pack(fill="both",expand=True,padx=15,pady=8)
        current={"record":None}
        def load(event=None):
            r=next((x for x in self.db.get_routes() if x["name"]==rv.get()),None);current["record"]=r;lb.delete(0,"end")
            if r:
                for s in r["stops"]:lb.insert("end",s)
        def move(d):
            sel=lb.curselection()
            if not sel:return
            i=sel[0];j=i+d
            if 0<=j<lb.size():
                v=lb.get(i);lb.delete(i);lb.insert(j,v);lb.selection_set(j)
        def add():
            available=[s for s in self.db.get_stops() if s not in lb.get(0,"end")]
            if not available:messagebox.showinfo("Stops","No unused stops available.");return
            win=tk.Toplevel(self.root);win.title("Add stop");choice=tk.StringVar(value=available[0])
            ttk.Combobox(win,textvariable=choice,values=available,state="readonly").pack(padx=12,pady=12)
            def commit():lb.insert("end",choice.get());win.destroy()
            ttk.Button(win,text="Add",command=commit).pack(pady=8)
        def save():
            r=current["record"];stops=list(lb.get(0,"end"))
            if not r:return
            if len(stops)<2 or len(stops)!=len(set(stops)):
                messagebox.showwarning("Invalid sequence","A route needs at least two unique stops.");return
            try:
                self.db.save_route(r["id"],r["name"],stops,r["minutes"],r["wait"],r["capacity"],r["fare"])
                self._audit("Edit route sequence",r["name"]+" ("+str(len(stops))+" stops)")
                messagebox.showinfo("Saved","Route sequence updated in the local database.");load()
            except Exception as e:messagebox.showerror("Save failed",str(e))
        bar=tk.Frame(p,bg="white");bar.pack(fill="x",padx=12,pady=12)
        for label,fn in [("Move up",lambda:move(-1)),("Move down",lambda:move(1)),("Add stop",add),("Remove stop",lambda:lb.delete(lb.curselection()[0]) if lb.curselection() else None),("Save",save)]:
            ttk.Button(bar,text=label,command=fn).pack(side="left",padx=3)
        combo.bind("<<ComboboxSelected>>",load);load()

    def gap_analysis_page(self):
        self.heading("Network gap analysis","Structural coverage from route-stop links; this is not a geographic walking-distance analysis.")
        routes=self.db.get_routes();stops=self.db.get_stops()
        usage={s:sum(s in r.get("stops",[]) for r in routes) for s in stops}
        groups=[("Stops with no route association",[(s,0) for s,n in usage.items() if n==0]),("Stops served by only one route",[(s,n) for s,n in usage.items() if n==1])]
        cards=tk.Frame(self.area,bg="#F3F6FA");cards.pack(fill="x",pady=10)
        vals=[("STOPS",len(stops)),("UNSERVED",sum(n==0 for n in usage.values())),("SINGLE-ROUTE",sum(n==1 for n in usage.values())),("ROUTE-STOP LINKS",sum(len(r.get("stops",[])) for r in routes))]
        for i,(label,value) in enumerate(vals):
            c=tk.Frame(cards,bg="white",padx=14,pady=12);tk.Label(c,text=label,bg="white",fg="#738397").pack(anchor="w");tk.Label(c,text=str(value),bg="white",fg="#2563EB",font=("Segoe UI",20,"bold")).pack(anchor="w",pady=4);c.grid(row=0,column=i,sticky="nsew",padx=5);cards.grid_columnconfigure(i,weight=1)
        for title,items in groups:
            p=self.panel(self.area,title);p.pack(fill="x",pady=6)
            if not items:tk.Label(p,text="No stops in this category.",bg="white",fg="#159783").pack(anchor="w",padx=14,pady=10)
            for name,n in items[:50]:tk.Label(p,text=f"{name} · {n} route(s)",bg="white",fg="#192D45").pack(anchor="w",padx=14,pady=4)
        p=self.panel(self.area,"Most connected stops");p.pack(fill="x",pady=6)
        for name,n in sorted(usage.items(),key=lambda x:(-x[1],x[0]))[:15]:tk.Label(p,text=f"{name} · {n} route(s)",bg="white",fg="#192D45").pack(anchor="w",padx=14,pady=4)

    def reports_page(self):
        self.heading("Reports and exports","Generate CSV, Excel and PDF summaries from the local network database.")
        p=self.panel(self.area,"Export network report","Vehicle position and occupancy fields are simulated. Fares are indicative project values.")
        p.pack(fill="x")
        def data():return self.db.get_routes(),self.db.get_stops(),self.sim.vehicles
        def csv_export():
            path=filedialog.asksaveasfilename(parent=self.root,defaultextension=".csv",filetypes=[("CSV","*.csv")],initialfile="ethiomove_report.csv")
            if not path:return
            routes,stops,vehicles=data()
            with open(path,"w",newline="",encoding="utf-8-sig") as f:
                w=csv.writer(f);w.writerow(["Route","Code","Distance km","Minutes","Indicative fare ETB","Stops"])
                for r in routes:w.writerow([r["name"],r.get("code"),r.get("distance_km"),r.get("minutes"),r.get("fare")," | ".join(r["stops"])])
                w.writerow([]);w.writerow(["Network stops"]);w.writerows([[s] for s in stops])
                w.writerow([]);w.writerow(["Simulated vehicle","Route","Progress","Occupancy %"])
                for v in vehicles:w.writerow([v.get("name"),v.get("route"),v.get("position"),v.get("occupancy")])
            self._audit("Export CSV",path);messagebox.showinfo("Export complete",path)
        def xlsx_export():
            try:from openpyxl import Workbook
            except ImportError:messagebox.showerror("Excel unavailable","Install openpyxl: py -m pip install openpyxl");return
            path=filedialog.asksaveasfilename(parent=self.root,defaultextension=".xlsx",filetypes=[("Excel","*.xlsx")],initialfile="ethiomove_report.xlsx")
            if not path:return
            routes,stops,vehicles=data();wb=Workbook();ws=wb.active;ws.title="Routes";ws.append(["Route","Code","Distance km","Minutes","Indicative fare ETB","Stop sequence"])
            for r in routes:ws.append([r["name"],r.get("code"),r.get("distance_km"),r.get("minutes"),r.get("fare")," → ".join(r["stops"])])
            sh=wb.create_sheet("Stops");sh.append(["Stop"]);[sh.append([s]) for s in stops]
            sh=wb.create_sheet("Simulated fleet");sh.append(["Vehicle","Route","Progress","Occupancy %"]);[sh.append([v.get("name"),v.get("route"),v.get("position"),v.get("occupancy")]) for v in vehicles]
            for sh in wb.worksheets:
                sh.freeze_panes="A2";sh.auto_filter.ref=sh.dimensions
                for col in sh.columns:sh.column_dimensions[col[0].column_letter].width=min(55,max(14,max(len(str(c.value or "")) for c in col)+2))
            wb.save(path);self._audit("Export Excel",path);messagebox.showinfo("Export complete",path)
        def pdf_export():
            try:
                from reportlab.lib.pagesizes import A4,landscape
                from reportlab.lib import colors
                from reportlab.lib.styles import getSampleStyleSheet
                from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
            except ImportError:messagebox.showerror("PDF unavailable","Install reportlab: py -m pip install reportlab");return
            path=filedialog.asksaveasfilename(parent=self.root,defaultextension=".pdf",filetypes=[("PDF","*.pdf")],initialfile="ethiomove_report.pdf")
            if not path:return
            routes,stops,vehicles=data();styles=getSampleStyleSheet();doc=SimpleDocTemplate(path,pagesize=landscape(A4),title="EthioMove Network Report")
            rows=[["Route","Code","Distance km","Minutes","Fare ETB","Stops"]]+[[str(r["name"]),str(r.get("code") or ""),str(r.get("distance_km",0)),str(r.get("minutes",0)),str(r.get("fare",0)),str(len(r["stops"]))] for r in routes]
            table=Table(rows,repeatRows=1);table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#14263D")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.3,colors.grey),("FONTSIZE",(0,0),(-1,-1),8)]))
            doc.build([Paragraph("EthioMove Network Report",styles["Title"]),Paragraph("Generated "+datetime.now().strftime("%Y-%m-%d %H:%M"),styles["Normal"]),Paragraph("Fares are indicative; vehicle data is simulated.",styles["Normal"]),Spacer(1,12),table,Paragraph(f"Stops: {len(stops)} · Simulated vehicles: {len(vehicles)}",styles["Normal"])])
            self._audit("Export PDF",path);messagebox.showinfo("Export complete",path)
        for label,fn in [("Export CSV",csv_export),("Export Excel (.xlsx)",xlsx_export),("Export PDF",pdf_export)]:ttk.Button(p,text=label,command=fn).pack(side="left",padx=10,pady=15)

    def admin_history_page(self):
        self.heading("Administrator activity history","A local record of administrator actions captured by EthioMove.")
        if self.user.get("role")!="admin":tk.Label(self.area,text="Administrator access required.",bg="#F3F6FA",fg="#B54747").pack(anchor="w");return
        p=self.panel(self.area,"Recent activity","Stored in the local database; this is not a cloud security log.");p.pack(fill="both",expand=True)
        with sqlite3.connect(self.db.path) as con:
            con.execute("CREATE TABLE IF NOT EXISTS em_admin_audit(id INTEGER PRIMARY KEY AUTOINCREMENT,actor TEXT,action TEXT,details TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
            rows=con.execute("SELECT created_at,actor,action,details FROM em_admin_audit ORDER BY id DESC LIMIT 500").fetchall()
        tree=ttk.Treeview(p,columns=("time","actor","action","details"),show="headings",height=18)
        for col,label,width in [("time","DATE / TIME",155),("actor","ADMIN",120),("action","ACTION",180),("details","DETAILS",430)]:tree.heading(col,text=label);tree.column(col,width=width,anchor="w")
        tree.pack(fill="both",expand=True,padx=12,pady=12)
        for row in rows:tree.insert("","end",values=row)
        if not rows:tk.Label(p,text="No recorded administrator actions yet.",bg="white",fg="#738397").pack(anchor="w",padx=16,pady=8)
