"""EthioMove — school-project desktop prototype using Python and Tkinter.
All transport information and vehicle movements are illustrative demo data.
"""
import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from database import TransportDB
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
        self.root.geometry("1240x790")
        self.root.minsize(980, 660)
        self.root.configure(bg=BG)
        self.db = TransportDB()
        self.simulator = VehicleSimulator()
        self.active_page = "Dashboard"
        self._style()
        self._shell()
        self.show_page("Dashboard")
        self._animate()

    def _style(self):
        style = ttk.Style()
        try: style.theme_use("clam")
        except tk.TclError: pass
        style.configure("Treeview", rowheight=30, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        style.configure("TButton", padding=7)
        style.configure("TCombobox", padding=6)

    def _shell(self):
        header = tk.Frame(self.root, bg=NAVY, height=76)
        header.pack(fill="x"); header.pack_propagate(False)
        tk.Label(header, text="EthioMove", bg=NAVY, fg="white",
                 font=("Segoe UI", 23, "bold")).pack(side="left", padx=22)
        tk.Label(header, text="SMART PUBLIC TRANSPORT", bg=NAVY, fg="#c9d9e8",
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=8, pady=(12,0))
        tk.Label(header, text="PYTHON DESKTOP PROTOTYPE", bg=NAVY, fg="#c9d9e8",
                 font=("Segoe UI", 8)).pack(side="right", padx=22)
        tk.Label(self.root,
            text="DEMO DATA ONLY  |  Vehicle locations, arrival estimates, fares and passenger levels are illustrative.",
            bg="#fff1d6", fg="#79520b", font=("Segoe UI", 9, "bold"), pady=8).pack(fill="x")
        body = tk.Frame(self.root, bg=BG); body.pack(fill="both", expand=True)
        self.sidebar = tk.Frame(body, bg="#102a43", width=195)
        self.sidebar.pack(side="left", fill="y"); self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar, text="MENU", bg="#102a43", fg="#91a9bf",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=20, pady=(22,12))
        self.nav_buttons = {}
        for name, symbol in [("Dashboard","▦"),("Transport Map","⌖"),("Journey Planner","⇄"),
                             ("Routes","☷"),("Vehicles","▣"),("Fares","¤"),
                             ("Assistant","✦"),("Admin","⚙")]:
            b=tk.Button(self.sidebar,text=f"  {symbol}   {name}",
                command=lambda p=name:self.show_page(p),anchor="w",relief="flat",bd=0,
                padx=12,pady=11,bg="#102a43",fg="#e5edf5",
                activebackground="#254866",activeforeground="white",
                font=("Segoe UI",10))
            b.pack(fill="x",padx=9,pady=2); self.nav_buttons[name]=b
        tk.Label(self.sidebar,text="ETHIOMOVE\nPython + Tkinter + SQLite",
                 bg="#102a43",fg="#91a9bf",justify="left",
                 font=("Segoe UI",8)).pack(side="bottom",anchor="w",padx=20,pady=20)
        self.content=tk.Frame(body,bg=BG)
        self.content.pack(side="left",fill="both",expand=True,padx=22,pady=20)
        tk.Label(self.root,text="Student prototype • Not connected to real vehicles, GPS devices or transport operators",
                 bg=BG,fg="#8291a2",font=("Segoe UI",8),pady=7).pack(fill="x",side="bottom")

    def _clear(self):
        for child in self.content.winfo_children(): child.destroy()

    def _heading(self,title,subtitle):
        tk.Label(self.content,text=title,bg=BG,fg=NAVY,font=("Segoe UI",20,"bold")).pack(anchor="w")
        tk.Label(self.content,text=subtitle,bg=BG,fg=MUTED,font=("Segoe UI",9)).pack(anchor="w",pady=(3,14))

    def _card(self,parent,title,value,color=BLUE):
        box=tk.Frame(parent,bg="white",padx=15,pady=12,highlightthickness=1,highlightbackground="#e0e7ef")
        tk.Label(box,text=title.upper(),bg="white",fg=MUTED,font=("Segoe UI",8,"bold")).pack(anchor="w")
        tk.Label(box,text=value,bg="white",fg=color,font=("Segoe UI",18,"bold")).pack(anchor="w",pady=(5,0))
        return box

    def show_page(self,page):
        self.active_page=page
        for name,b in self.nav_buttons.items():
            b.configure(bg="#254866" if name==page else "#102a43",fg="white" if name==page else "#e5edf5")
        self._clear()
        {"Dashboard":self._dashboard,"Transport Map":self._map_page,
         "Journey Planner":self._planner,"Routes":self._routes_page,
         "Vehicles":self._vehicles_page,"Fares":self._fares_page,
         "Assistant":self._assistant_page,"Admin":self._admin_page}[page]()

    def _draw_map(self,canvas):
        canvas.delete("all")
        w=max(canvas.winfo_width(),520); h=max(canvas.winfo_height(),300)
        canvas.create_text(14,12,text="SCHEMATIC DEMO — NOT A GEOGRAPHIC MAP",anchor="nw",
                           fill="#8291a2",font=("Segoe UI",8,"bold"))
        stops=self.db.get_stops()
        if len(stops)<2: return
        y=int(h*.58); xs=[int(45+i*(w-90)/(len(stops)-1)) for i in range(len(stops))]
        canvas.create_line(xs[0],y,xs[-1],y,fill="#a9bfd1",width=8,capstyle="round")
        for x,s in zip(xs,stops):
            canvas.create_oval(x-7,y-7,x+7,y+7,fill=BLUE,outline="white",width=2)
            canvas.create_text(x,y+23,text=s,fill=NAVY,font=("Segoe UI",8,"bold"))
        for v in self.simulator.vehicles:
            x=int(45+v["position"]*(w-90))
            canvas.create_oval(x-10,y-48,x+10,y-28,fill=GREEN,outline="white",width=2)
            canvas.create_text(x,y-60,text=v["name"],fill=GREEN,font=("Segoe UI",8,"bold"))

    def _dashboard(self):
        self._heading("Dashboard","An overview of the EthioMove transport demonstration.")
        routes=self.db.get_routes(); stops=self.db.get_stops()
        row=tk.Frame(self.content,bg=BG); row.pack(fill="x",pady=(0,16))
        for title,val,col in [("Sample routes",len(routes),BLUE),("Sample stops",len(stops),GREEN),
                              ("Demo vehicles",len(self.simulator.vehicles),"#9366bd"),("Data storage","SQLite","#bd7b24")]:
            self._card(row,title,str(val),col).pack(side="left",fill="x",expand=True,padx=(0,9))
        columns=tk.Frame(self.content,bg=BG); columns.pack(fill="both",expand=True)
        left=tk.Frame(columns,bg="white",padx=14,pady=12,highlightthickness=1,highlightbackground="#e0e7ef")
        left.pack(side="left",fill="both",expand=True,padx=(0,12))
        tk.Label(left,text="Vehicle movement overview",bg="white",fg=NAVY,font=("Segoe UI",12,"bold")).pack(anchor="w")
        self.dashboard_canvas=tk.Canvas(left,bg="#fbfdff",height=330,highlightthickness=0)
        self.dashboard_canvas.pack(fill="both",expand=True,pady=10); self._draw_map(self.dashboard_canvas)
        side=tk.Frame(columns,bg=BG,width=235); side.pack(side="left",fill="y"); side.pack_propagate(False)
        self._card(side,"Example waiting time","8 min").pack(fill="x",pady=(0,10))
        self._card(side,"Example passenger level","Moderate",GREEN).pack(fill="x",pady=(0,10))
        box=tk.Frame(side,bg="white",padx=13,pady=13); box.pack(fill="x")
        tk.Label(box,text="QUICK LINKS",bg="white",fg=NAVY,font=("Segoe UI",10,"bold")).pack(anchor="w",pady=(0,8))
        for label,target in [("Plan a journey","Journey Planner"),("Browse routes","Routes"),("Ask assistant","Assistant")]:
            ttk.Button(box,text=label,command=lambda p=target:self.show_page(p)).pack(fill="x",pady=4)

    def _map_page(self):
        self._heading("Transport Map","Sample stops and simulated moving vehicles on a schematic line.")
        panel=tk.Frame(self.content,bg="white",padx=12,pady=12); panel.pack(fill="both",expand=True)
        self.map_canvas=tk.Canvas(panel,bg="#fbfdff",highlightthickness=0)
        self.map_canvas.pack(fill="both",expand=True)
        self.map_canvas.bind("<Configure>",lambda _e:self._draw_map(self.map_canvas))
        self._draw_map(self.map_canvas)

    def _planner(self):
        self._heading("Journey Planner","Select an origin and destination to find available sample routes.")
        panel=tk.Frame(self.content,bg="white",padx=18,pady=18); panel.pack(fill="x")
        tk.Label(panel,text="Starting point",bg="white",fg=NAVY,font=("Segoe UI",10,"bold")).grid(row=0,column=0,sticky="w",padx=(0,14))
        tk.Label(panel,text="Destination",bg="white",fg=NAVY,font=("Segoe UI",10,"bold")).grid(row=0,column=1,sticky="w")
        stops=self.db.get_stops()
        self.start_var=tk.StringVar(value=stops[0] if stops else "")
        self.end_var=tk.StringVar(value=stops[-1] if len(stops)>1 else "")
        self.start_box=ttk.Combobox(panel,textvariable=self.start_var,values=stops,state="readonly",width=24)
        self.end_box=ttk.Combobox(panel,textvariable=self.end_var,values=stops,state="readonly",width=24)
        self.start_box.grid(row=1,column=0,padx=(0,14),pady=8)
        self.end_box.grid(row=1,column=1,pady=8)
        ttk.Button(panel,text="Find routes",command=self._find_routes).grid(row=1,column=2,padx=14)
        self.results=tk.Frame(self.content,bg=BG); self.results.pack(fill="both",expand=True,pady=14)
        self._find_routes()

    def _find_routes(self):
        if not hasattr(self,"results") or not self.results.winfo_exists(): return
        for c in self.results.winfo_children(): c.destroy()
        start,end=self.start_var.get(),self.end_var.get()
        found=[]
        for r in self.db.get_routes():
            if start in r["stops"] and end in r["stops"] and r["stops"].index(start)<r["stops"].index(end):
                found.append(r)
        if not found:
            tk.Label(self.results,text="No direct sample route found. Try another pair of stops.",
                     bg=BG,fg=MUTED,font=("Segoe UI",10)).pack(anchor="w"); return
        for r in found:
            card=tk.Frame(self.results,bg="white",padx=16,pady=13,highlightthickness=1,highlightbackground="#e0e7ef")
            card.pack(fill="x",pady=5)
            tk.Label(card,text=r["name"],bg="white",fg=NAVY,font=("Segoe UI",12,"bold")).pack(anchor="w")
            tk.Label(card,text="  →  ".join(r["stops"]),bg="white",fg=MUTED,font=("Segoe UI",9)).pack(anchor="w",pady=4)
            tk.Label(card,text=f'Example journey: {r["minutes"]} min   •   Wait: {r["wait"]} min   •   Fare: {r["fare"]:.2f} ETB   •   Passenger level: {r["capacity"]}',
                     bg="white",fg=GREEN,font=("Segoe UI",9,"bold")).pack(anchor="w")

    def _tree(self,parent,columns,headings):
        tree=ttk.Treeview(parent,columns=columns,show="headings")
        for c,h,w in zip(columns,headings,[max(120,800//len(columns))]*len(columns)):
            tree.heading(c,text=h); tree.column(c,width=w,anchor="w")
        return tree

    def _routes_page(self):
        self._heading("Route Directory","Browse the routes stored in the local SQLite database.")
        tree=self._tree(self.content,("name","stops","minutes","wait","fare","capacity"),
                        ("Route","Stops","Journey min","Wait min","Fare ETB","Passenger level"))
        for r in self.db.get_routes():
            tree.insert("","end",iid=str(r["id"]),values=(r["name"]," → ".join(r["stops"]),r["minutes"],r["wait"],f'{r["fare"]:.2f}',r["capacity"]))
        tree.pack(fill="both",expand=True,pady=8)

    def _vehicles_page(self):
        self._heading("Vehicles","The vehicles below are simulated demo entries, not actual public vehicles.")
        tree=self._tree(self.content,("name","route","position","status"),("Demo vehicle","Sample route","Demo position","Status"))
        for i,v in enumerate(self.simulator.vehicles):
            tree.insert("","end",iid=v["name"],values=(v["name"],"Sample route",f'{v["position"]:.0%}',"Simulated"))
        tree.pack(fill="x",pady=8); self.vehicle_tree=tree
        tk.Label(self.content,text="Vehicle markers move automatically while the application is open.",
                 bg=BG,fg=MUTED,font=("Segoe UI",9)).pack(anchor="w",pady=8)

    def _fares_page(self):
        self._heading("Fare Information","Illustrative sample fares stored with each route. Confirm real fares with operators.")
        for r in self.db.get_routes():
            box=tk.Frame(self.content,bg="white",padx=16,pady=12,highlightthickness=1,highlightbackground="#e0e7ef")
            box.pack(fill="x",pady=5)
            tk.Label(box,text=r["name"],bg="white",fg=NAVY,font=("Segoe UI",11,"bold")).pack(side="left")
            tk.Label(box,text=f'{r["fare"]:.2f} ETB (sample)',bg="white",fg=GREEN,font=("Segoe UI",10,"bold")).pack(side="right")

    def _assistant_page(self):
        self._heading("Journey Assistant","A built-in offline helper for the sample routes. It does not call an online AI service.")
        panel=tk.Frame(self.content,bg="white",padx=16,pady=16); panel.pack(fill="both",expand=True)
        self.chat=tk.Text(panel,height=16,wrap="word",state="disabled",font=("Segoe UI",10),bd=0)
        self.chat.pack(fill="both",expand=True,pady=(0,10))
        entryrow=tk.Frame(panel,bg="white"); entryrow.pack(fill="x")
        self.chat_input=tk.Entry(entryrow,font=("Segoe UI",10))
        self.chat_input.pack(side="left",fill="x",expand=True,padx=(0,8),ipady=7)
        self.chat_input.bind("<Return>",lambda _e:self._assistant_reply())
        ttk.Button(entryrow,text="Send",command=self._assistant_reply).pack(side="right")
        self._chat_add("EthioMove helper","Hello! Ask me about routes, stops, fares, or how to use the journey planner.")

    def _chat_add(self,speaker,text):
        self.chat.configure(state="normal")
        self.chat.insert("end",f"{speaker}: {text}\n\n")
        self.chat.configure(state="disabled"); self.chat.see("end")

    def _assistant_reply(self):
        question=self.chat_input.get().strip()
        if not question: return
        self.chat_input.delete(0,"end"); self._chat_add("You",question)
        q=question.casefold(); routes=self.db.get_routes()
        if any(word in q for word in ("fare","price","cost")):
            answer="Sample fares:\n"+"\n".join(f'{r["name"]}: {r["fare"]:.2f} ETB (illustrative)' for r in routes)
        elif any(word in q for word in ("route","travel","go","journey","from","to")):
            answer="Available sample routes:\n"+"\n".join(f'{r["name"]}: {" → ".join(r["stops"])} ({r["minutes"]} min sample journey)' for r in routes)
        elif "stop" in q:
            answer="Stops currently in the demo: "+", ".join(self.db.get_stops())
        elif "wait" in q or "arrival" in q:
            answer="Waiting-time values are examples only. Open Journey Planner to see the sample wait listed for each route."
        elif "admin" in q or "add" in q:
            answer="Open Admin to add or remove sample stops and create, edit, or delete routes."
        else:
            answer="I can help with sample routes, stops, fares, waiting-time examples, and the journey planner. Try asking: 'What routes are available?'"
        self._chat_add("EthioMove helper",answer+"\n\nReminder: all transport data is illustrative, not live.")

    def _admin_page(self):
        self._heading("Admin Panel","Manage the local demonstration data. Changes are saved in ethiomove.db.")
        actions=tk.Frame(self.content,bg=BG); actions.pack(fill="x",pady=(0,12))
        ttk.Button(actions,text="Add route",command=self._route_dialog).pack(side="left",padx=(0,6))
        ttk.Button(actions,text="Edit selected route",command=self._edit_selected_route).pack(side="left",padx=6)
        ttk.Button(actions,text="Delete selected route",command=self._delete_selected_route).pack(side="left",padx=6)
        ttk.Button(actions,text="Add stop",command=self._add_stop).pack(side="left",padx=6)
        ttk.Button(actions,text="Delete selected stop",command=self._delete_stop).pack(side="left",padx=6)
        self.admin_routes=self._tree(self.content,("name","stops","minutes","wait","fare","capacity"),
                         ("Route","Stops","Journey min","Wait min","Fare ETB","Passenger level"))
        self.admin_routes.pack(fill="both",expand=True)
        self.admin_stops=tk.Listbox(self.content,height=4,font=("Segoe UI",9),exportselection=False)
        self.admin_stops.pack(fill="x",pady=(10,0))
        self._refresh_admin()

    def _refresh_admin(self):
        if not hasattr(self,"admin_routes") or not self.admin_routes.winfo_exists(): return
        for item in self.admin_routes.get_children(): self.admin_routes.delete(item)
        for r in self.db.get_routes():
            self.admin_routes.insert("","end",iid=str(r["id"]),values=(r["name"]," → ".join(r["stops"]),r["minutes"],r["wait"],f'{r["fare"]:.2f}',r["capacity"]))
        self.admin_stops.delete(0,"end")
        for s in self.db.get_stops(): self.admin_stops.insert("end",s)

    def _route_dialog(self,route=None):
        win=tk.Toplevel(self.root); win.title("Edit route" if route else "Add route")
        win.transient(self.root); win.grab_set(); win.configure(bg=BG); win.resizable(False,False)
        fields={}
        labels=[("Route name","name"),("Stops in order (comma separated)","stops"),
                ("Journey minutes","minutes"),("Waiting minutes","wait"),
                ("Passenger level (Available/Moderate/Busy)","capacity"),("Sample fare (ETB)","fare")]
        defaults={"name":route["name"] if route else "",
                  "stops":", ".join(route["stops"]) if route else "",
                  "minutes":str(route["minutes"]) if route else "30",
                  "wait":str(route["wait"]) if route else "5",
                  "capacity":route["capacity"] if route else "Moderate",
                  "fare":str(route["fare"]) if route else "20"}
        for i,(label,key) in enumerate(labels):
            tk.Label(win,text=label,bg=BG,fg=NAVY,font=("Segoe UI",9,"bold")).grid(row=i,column=0,sticky="w",padx=14,pady=6)
            ent=tk.Entry(win,width=38); ent.insert(0,defaults[key]); ent.grid(row=i,column=1,padx=14,pady=6)
            fields[key]=ent
        def save():
            try:
                stops=[s.strip() for s in fields["stops"].get().split(",") if s.strip()]
                known=self.db.get_stops()
                missing=[s for s in stops if s not in known]
                if missing: raise ValueError("Add these stops in Admin first: "+", ".join(missing))
                self.db.save_route(route["id"] if route else None,fields["name"].get(),stops,
                    int(fields["minutes"].get()),int(fields["wait"].get()),
                    fields["capacity"].get().strip() or "Unknown",float(fields["fare"].get()))
                win.destroy(); self._refresh_admin()
            except (ValueError,Exception) as exc:
                messagebox.showerror("Cannot save route",str(exc),parent=win)
        ttk.Button(win,text="Save route",command=save).grid(row=len(labels),column=1,sticky="e",padx=14,pady=12)

    def _selected_route(self):
        selection=self.admin_routes.selection()
        if not selection:
            messagebox.showinfo("Select a route","Choose a route from the table first."); return None
        rid=int(selection[0])
        return next((r for r in self.db.get_routes() if r["id"]==rid),None)

    def _edit_selected_route(self):
        r=self._selected_route()
        if r: self._route_dialog(r)

    def _delete_selected_route(self):
        r=self._selected_route()
        if r and messagebox.askyesno("Confirm deletion",f'Delete route "{r["name"]}"?'):
            self.db.delete_route(r["id"]); self._refresh_admin()

    def _add_stop(self):
        name=simpledialog.askstring("Add stop","Enter the new stop name:",parent=self.root)
        if name:
            try: self.db.add_stop(name); self._refresh_admin()
            except Exception as exc: messagebox.showerror("Cannot add stop",str(exc))

    def _delete_stop(self):
        selection=self.admin_stops.curselection()
        if not selection:
            messagebox.showinfo("Select a stop","Choose a stop from the list first."); return
        name=self.admin_stops.get(selection[0])
        if messagebox.askyesno("Confirm deletion",f'Delete stop "{name}"?'):
            try: self.db.delete_stop(name); self._refresh_admin()
            except Exception as exc: messagebox.showerror("Cannot delete stop",str(exc))

    def _animate(self):
        if self.active_page=="Dashboard" and hasattr(self,"dashboard_canvas"):
            self._draw_map(self.dashboard_canvas)
        if self.active_page=="Transport Map" and hasattr(self,"map_canvas"):
            self._draw_map(self.map_canvas)
        if self.active_page=="Vehicles" and hasattr(self,"vehicle_tree"):
            for v in self.simulator.vehicles:
                if self.vehicle_tree.exists(v["name"]):
                    self.vehicle_tree.item(v["name"],values=(v["name"],"Sample route",f'{v["position"]:.0%}',"Simulated"))
        self.simulator.advance()
        self.root.after(900,self._animate)

if __name__=="__main__":
    root=tk.Tk()
    app=EthioMoveApp(root)
    root.mainloop()
