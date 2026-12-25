"""EthioMove Addis Ababa public transport desktop prototype."""
import tkinter as tk
import sys
import traceback
import threading
import queue
import customtkinter as ctk
from tkinter import ttk, messagebox, simpledialog
from database import TransportDB
from gps_simulator import VehicleSimulator
from map_view import AddisMapView
from mobility import JourneyEngine, CapacityDemo, Analytics
from my_ai_app import Assistant
from auth import authenticate, create_first_admin, count_users
from gtfs_importer import import_bus_feed
from features import FeaturePages
from advanced_features import AdvancedFeaturePages

P={"bg":"#F3F6FA","white":"#FFFFFF","nav":"#14263D","nav2":"#213D5B","ink":"#192D45","muted":"#738397","line":"#E3EAF2","blue":"#3478F6","teal":"#159783","amber":"#D18B25"}
FONT="Segoe UI"

class EthioMoveApp(FeaturePages, AdvancedFeaturePages):
    PAGES=["Overview","Live map","Plan a trip","Compare journeys","Stops","Routes","Fleet","Fares","Saved journeys","Assistant","Arrivals","Service alerts","Settings","Feedback","Analytics","Advanced analytics","Data quality","Manage data","AI assistant 2.0","Route editor","Reports","Network gap analysis","Admin history"]
    PASSENGER_PAGES=["Overview","Plan a trip","Compare journeys","Live map","Arrivals","Stops","Routes","Fleet","Fares","Saved journeys","Feedback","Settings"]
    ADMIN_PAGES=["Overview","Live map","Arrivals","Routes","Stops","Fleet","Fares","Plan a trip","Compare journeys","Reports","Feedback","Settings","Admin history"]
    def __init__(self,root,user=None):
        self.user=user or {'role':'user','full_name':'Passenger'}
        self.active=True
        self.root=root; root.title("EthioMove | Urban Mobility"); root.geometry("1380x860"); root.minsize(1100,720); root.configure(fg_color=P["bg"])
        self.db=TransportDB()
        # Import the local GTFS network automatically on first launch after the files are added.
        # Preserve an existing GTFS import so manual admin edits are not overwritten on every start.
        try:
            if not any(route.get("source") for route in self.db.get_routes()):
                import_result = import_bus_feed(self.db)
                print("GTFS import complete:", import_result)
        except Exception as exc:
            print("GTFS auto-import skipped:", exc)
        self.db.sync_simulated_bus_fleet()
        self.sim=VehicleSimulator(self.db.get_vehicles()); self.capacity=CapacityDemo(self.sim.vehicles); self.journeys=JourneyEngine(self.db); self.analytics=Analytics(self.db); self.assistant=Assistant(self.db); self.page="Overview"; self.init_feature_pages(); ctk.set_appearance_mode(self.feature_store.preferences()["theme"])
        self.style=ttk.Style()
        try:self.style.theme_use("clam")
        except tk.TclError:pass
        self.style.configure("Treeview",rowheight=34,font=(FONT,9),background="white",fieldbackground="white",foreground=P["ink"])
        self.style.configure("Treeview.Heading",font=(FONT,9,"bold"),padding=9,background="#EEF3F8",foreground=P["muted"])
        self.style.configure("TButton",font=(FONT,9,"bold"),padding=8)
        self._shell(); self.show_page("Overview"); self._tick()
    def _shell(self):
        side=ctk.CTkFrame(self.root,fg_color=P["nav"],corner_radius=0,width=250)
        side.pack(side="left",fill="y"); side.pack_propagate(False)
        brand=ctk.CTkFrame(side,fg_color="transparent");brand.pack(fill="x",padx=18,pady=(20,20))
        logo=tk.Canvas(brand,width=46,height=46,bg=P["nav"],highlightthickness=0);logo.pack(side="left")
        logo.create_oval(4,3,42,41,fill=P["blue"],outline="")
        logo.create_line(13,24,21,24,27,16,34,30,fill="white",width=3,smooth=True)
        logo.create_oval(10,21,16,27,fill="white",outline="");logo.create_oval(31,27,37,33,fill="white",outline="")
        ctk.CTkLabel(brand,text="EthioMove\nURBAN MOBILITY",justify="left",text_color="white",
            font=ctk.CTkFont(family=FONT,size=15,weight="bold")).pack(side="left",padx=10)
        ctk.CTkLabel(side,text=("ADMINISTRATOR WORKSPACE" if self.user.get("role")=="admin" else "PASSENGER WORKSPACE"),text_color="#8FA5BC",
            font=ctk.CTkFont(family=FONT,size=10,weight="bold")).pack(anchor="w",padx=22,pady=(0,8))
        nav_wrap=tk.Frame(side,bg=P["nav"]);nav_wrap.pack(fill="both",expand=True,padx=(5,3),pady=(0,8))
        nav_canvas=tk.Canvas(nav_wrap,bg=P["nav"],highlightthickness=0,width=225)
        nav_scroll=ttk.Scrollbar(nav_wrap,orient="vertical",command=nav_canvas.yview)
        nav_canvas.configure(yscrollcommand=nav_scroll.set)
        nav_scroll.pack(side="right",fill="y");nav_canvas.pack(side="left",fill="both",expand=True)
        nav_inner=tk.Frame(nav_canvas,bg=P["nav"]);nav_window=nav_canvas.create_window((0,0),window=nav_inner,anchor="nw")
        nav_inner.bind("<Configure>",lambda e:nav_canvas.configure(scrollregion=nav_canvas.bbox("all")))
        nav_canvas.bind("<Configure>",lambda e:nav_canvas.itemconfigure(nav_window,width=e.width))
        self.nav={}
        passenger_groups=[
            ("YOUR JOURNEY", [("Overview","⌂"),("Plan a trip","➜"),("Compare journeys","⇄"),("Live map","⌖")]),
            ("NETWORK", [("Arrivals","◷"),("Stops","●"),("Routes","▤"),("Fleet","▣"),("Fares","◇")]),
            ("PERSONAL", [("Saved journeys","☆"),("Feedback","✉"),("Settings","⚙")]),
        ]
        admin_groups=[
            ("MONITOR", [("Overview","⌂"),("Live map","⌖"),("Arrivals","◷")]),
            ("NETWORK MANAGEMENT", [("Routes","▤"),("Stops","●"),("Fleet","▣"),("Fares","◇")]),
            ("JOURNEY TOOLS", [("Plan a trip","➜"),("Compare journeys","⇄")]),
            ("ADMINISTRATION", [("Reports","▥"),("Feedback","✉"),("Settings","⚙"),("Admin history","◷")]),
        ]
        groups=admin_groups if self.user.get("role")=="admin" else passenger_groups
        for group_title, items in groups:
            tk.Label(nav_inner,text=group_title,bg=P["nav"],fg="#8299B2",
                     font=(FONT,8,"bold"),anchor="w").pack(fill="x",padx=15,pady=(13,4))
            for name, glyph in items:
                label={"Fleet":"Fleet management" if self.user.get("role")=="admin" else "Fleet",
                       "Arrivals":"Arrivals & alerts"}.get(name,name)
                b=ctk.CTkButton(nav_inner,text=f"{glyph}   {self.tr(label)}",anchor="w",height=40,
                    corner_radius=9,fg_color="transparent",hover_color=P["nav2"],text_color="#D6E1EC",
                    font=ctk.CTkFont(family=FONT,size=12),command=lambda n=name:self.show_page(n))
                b.pack(fill="x",padx=7,pady=2);self.nav[name]=b
        def nav_wheel(event):
            if getattr(event,"delta",0):nav_canvas.yview_scroll(int(-event.delta/120),"units")
            elif getattr(event,"num",None)==4:nav_canvas.yview_scroll(-3,"units")
            elif getattr(event,"num",None)==5:nav_canvas.yview_scroll(3,"units")
        def nav_enter(event):
            nav_canvas.bind_all("<MouseWheel>",nav_wheel);nav_canvas.bind_all("<Button-4>",nav_wheel);nav_canvas.bind_all("<Button-5>",nav_wheel)
        def nav_leave(event):
            nav_canvas.unbind_all("<MouseWheel>");nav_canvas.unbind_all("<Button-4>");nav_canvas.unbind_all("<Button-5>")
        nav_canvas.bind("<Enter>",nav_enter);nav_canvas.bind("<Leave>",nav_leave)
        foot=ctk.CTkFrame(side,fg_color=P["nav2"],corner_radius=14);foot.pack(side="bottom",fill="x",padx=12,pady=12)
        ctk.CTkLabel(foot,text="ETHIOMOVE NETWORK",text_color="#9BB9D3",
            font=ctk.CTkFont(family=FONT,size=9,weight="bold")).pack(anchor="w",padx=12,pady=(10,2))
        ctk.CTkLabel(foot,text="GTFS 2026 · Simulated buses",text_color="white",
            font=ctk.CTkFont(family=FONT,size=10)).pack(anchor="w",padx=12,pady=(0,10))
        main=ctk.CTkFrame(self.root,fg_color=P["bg"],corner_radius=0);main.pack(side="left",fill="both",expand=True)
        top=ctk.CTkFrame(main,fg_color=P["white"],corner_radius=0,height=66);top.pack(fill="x");top.pack_propagate(False)
        ctk.CTkLabel(top,text="ADDIS ABABA  /  TRANSPORT NETWORK",text_color=P["muted"],
            font=ctk.CTkFont(family=FONT,size=10,weight="bold")).pack(side="left",padx=24)
        ctk.CTkLabel(top,text="●  "+self.user["role"].upper(),fg_color="#E5F6F2",text_color=P["teal"],
            corner_radius=9,font=ctk.CTkFont(family=FONT,size=10,weight="bold")).pack(side="right",padx=(8,20),pady=12)
        ctk.CTkButton(top,text="Logout",width=84,height=34,corner_radius=9,fg_color=P["nav"],
            hover_color=P["nav2"],command=self.logout).pack(side="right",padx=(8,4),pady=12)
        notice=ctk.CTkFrame(main,fg_color="#FFF3DC",corner_radius=0,height=34);notice.pack(fill="x");notice.pack_propagate(False)
        ctk.CTkLabel(notice,text="GTFS route data  ·  Bus movement and occupancy are simulated, not live.",
            text_color="#805712",font=ctk.CTkFont(family=FONT,size=10,weight="bold")).pack(anchor="w",padx=24,pady=7)
        workspace=tk.Frame(main,bg=P["bg"]);workspace.pack(fill="both",expand=True)
        self.content_canvas=tk.Canvas(workspace,bg=P["bg"],highlightthickness=0)
        self.content_scrollbar=ttk.Scrollbar(workspace,orient="vertical",command=self.content_canvas.yview)
        self.content_canvas.configure(yscrollcommand=self.content_scrollbar.set)
        self.content_scrollbar.pack(side="right",fill="y");self.content_canvas.pack(side="left",fill="both",expand=True)
        self.area=tk.Frame(self.content_canvas,bg=P["bg"]);self.area_window=self.content_canvas.create_window((0,0),window=self.area,anchor="nw")
        self.area.bind("<Configure>",lambda event:self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all")))
        self.content_canvas.bind("<Configure>",lambda event:self.content_canvas.itemconfigure(self.area_window,width=event.width))
        self.content_canvas.bind("<Enter>",self._enable_workspace_scroll);self.content_canvas.bind("<Leave>",self._disable_workspace_scroll)
        ctk.CTkLabel(main,text="EthioMove student prototype  •  Python + CustomTkinter + SQLite",
            text_color="#8B9AAC",font=ctk.CTkFont(family=FONT,size=9)).pack(side="bottom",pady=8)
        self._build_floating_chat(main)
    def _enable_workspace_scroll(self,event=None):
        self.content_canvas.bind_all("<MouseWheel>",self._scroll_workspace)
        self.content_canvas.bind_all("<Button-4>",lambda e:self.content_canvas.yview_scroll(-3,"units"))
        self.content_canvas.bind_all("<Button-5>",lambda e:self.content_canvas.yview_scroll(3,"units"))

    def _disable_workspace_scroll(self,event=None):
        self.content_canvas.unbind_all("<MouseWheel>")
        self.content_canvas.unbind_all("<Button-4>")
        self.content_canvas.unbind_all("<Button-5>")

    def _scroll_workspace(self,event):
        delta=getattr(event,"delta",0)
        if delta:
            self.content_canvas.yview_scroll(int(-delta/120),"units")

    def _build_floating_chat(self,parent):
        self.floating_chat=ctk.CTkFrame(parent,fg_color="white",corner_radius=16,
                                        border_width=1,border_color=P["line"],width=360,height=430)
        self.floating_chat_open=False
        self.floating_chat.pack_propagate(False)
        self.floating_chat_button=ctk.CTkButton(
            parent,text="🤖",width=58,height=58,corner_radius=29,
            fg_color=P["blue"],hover_color=P["nav2"],font=ctk.CTkFont(size=24),
            command=self._toggle_floating_chat)
        self.floating_chat_button.place(relx=1.0,rely=1.0,anchor="se",x=-24,y=-42)
        header=ctk.CTkFrame(self.floating_chat,fg_color=P["nav"],corner_radius=12)
        header.pack(fill="x",padx=8,pady=8)
        ctk.CTkLabel(header,text="🤖 EthioMove Assistant",text_color="white",
                     font=ctk.CTkFont(family=FONT,size=13,weight="bold")
                     ).pack(side="left",padx=12,pady=12)
        ctk.CTkButton(header,text="×",width=30,height=28,fg_color="transparent",
                      hover_color=P["nav2"],command=self._toggle_floating_chat
                      ).pack(side="right",padx=8)
        self.float_chat_text=tk.Text(self.floating_chat,wrap="word",state="disabled",
            font=(FONT,9),bg="#FAFCFE",bd=0,padx=10,pady=10)
        self.float_chat_text.pack(fill="both",expand=True,padx=10,pady=(0,8))
        entry_row=ctk.CTkFrame(self.floating_chat,fg_color="white")
        entry_row.pack(fill="x",padx=10,pady=(0,10))
        self.float_chat_entry=ctk.CTkEntry(entry_row,placeholder_text="Ask about routes or trips...")
        self.float_chat_entry.pack(side="left",fill="x",expand=True,padx=(0,6))
        self.float_chat_entry.bind("<Return>",lambda event:self._floating_chat_reply())
        ctk.CTkButton(entry_row,text="Send",width=60,command=self._floating_chat_reply
                      ).pack(side="right")
        self._floating_chat_add("EthioMove","Hi! I can explain the app and help with Addis Ababa bus routes.")

    def _toggle_floating_chat(self):
        if self.floating_chat_open:
            self.floating_chat.place_forget()
            self.floating_chat_open=False
        else:
            self.floating_chat.place(relx=1.0,rely=1.0,anchor="se",x=-24,y=-112)
            self.floating_chat.lift()
            self.floating_chat_button.lift()
            self.floating_chat_open=True
            self.float_chat_entry.focus_set()

    def _floating_chat_add(self,who,message):
        self.float_chat_text.configure(state="normal")
        self.float_chat_text.insert("end",who+"\n"+message+"\n\n")
        self.float_chat_text.configure(state="disabled")
        self.float_chat_text.see("end")

    def _floating_chat_reply(self):
        question=self.float_chat_entry.get().strip()
        if not question:return
        self.float_chat_entry.delete(0,"end")
        self._floating_chat_add("YOU",question)
        answer=self.assistant.answer_api(question)
        if not answer:
            answer=self.assistant.answer_offline(question)
            reason=getattr(self.assistant,"last_error",None)
            if reason: answer += "\\n\\nAI service unavailable: "+reason
        self._floating_chat_add("ETHIOMOVE",answer)

    def clear(self):
        for w in self.area.winfo_children():w.destroy()
    def heading(self,title,sub):
        scale=self.feature_store.preferences()["font_scale"] if hasattr(self,"feature_store") else 10
        tk.Label(self.area,text=self.tr(title),bg=P["bg"],fg=P["ink"],font=(FONT,scale+12,"bold")).pack(anchor="w")
        tk.Label(self.area,text=self.tr(sub),bg=P["bg"],fg=P["muted"],font=(FONT,scale-1)).pack(anchor="w",pady=(4,17))
    def panel(self,parent,title=None,sub=None):
        f=ctk.CTkFrame(parent,fg_color=P["white"],corner_radius=16,border_width=0)
        if title:
            ctk.CTkLabel(f,text=title,text_color=P["ink"],
                font=ctk.CTkFont(family=FONT,size=14,weight="bold")
                ).pack(anchor="w",padx=20,pady=(18,3))
            if sub:
                ctk.CTkLabel(f,text=sub,text_color=P["muted"],
                    font=ctk.CTkFont(family=FONT,size=10)
                    ).pack(anchor="w",padx=20,pady=(0,8))
        return f
    def show_page(self,name):
        pages={"Overview":self.dashboard,"Live map":self.map_page,"Plan a trip":self.planner,
               "Compare journeys":self.compare_page,"Stops":self.stops_page,
               "Routes":self.routes_page,"Fleet":self.enhanced_fleet_page,"Fares":self.fares_page,
               "Saved journeys":self.saved_journeys_page,"Assistant":self.assistant_page,
               "Arrivals":self.arrivals_page,
               "Analytics":self.analytics_page,"Advanced analytics":self.advanced_analytics_page,
               "Service alerts":self.alerts_page,"Settings":self.settings_page,
               "Feedback":self.feedback_page,"Data quality":self.data_quality_page,
               "Manage data":self.admin_page,"AI assistant 2.0":self.ai_v2_page,
               "Route editor":self.route_editor_page,"Reports":self.reports_page,
               "Network gap analysis":self.gap_analysis_page,"Admin history":self.admin_history_page}
        allowed=self.ADMIN_PAGES if self.user.get("role")=="admin" else self.PASSENGER_PAGES
        if name not in allowed:
            messagebox.showerror("Access denied","This page is not available for your account role.",parent=self.root)
            return
        if name not in pages:
            raise ValueError("Unknown EthioMove page: " + str(name))
        self.page=name
        for n,b in self.nav.items():
            icon_text=b.cget("text").split("   ")[0]
            nav_label={"Assistant":"AI assistant","Service alerts":"Alerts"}.get(n,n)
            b.configure(text=f"{icon_text}   {self.tr(nav_label)}",
                        fg_color=P["nav2"] if n==name else "transparent",
                        text_color="white" if n==name else "#D6E1EC")
        self.clear()
        try:
            pages[name]()
        except Exception:
            details=traceback.format_exc()
            try:
                from pathlib import Path
                with Path(__file__).resolve().with_name("startup_error.txt").open("a",encoding="utf-8") as log:
                    log.write("\n\n--- Page error: " + name + " ---\n" + details)
            except OSError:
                pass
            self.clear()
            card=ctk.CTkFrame(self.area,fg_color=P["white"],corner_radius=18)
            card.pack(fill="both",expand=True,padx=12,pady=12)
            ctk.CTkLabel(card,text=name + " could not be displayed",
                         text_color="#B54747",
                         font=ctk.CTkFont(family=FONT,size=21,weight="bold")
                         ).pack(anchor="w",padx=26,pady=(26,8))
            ctk.CTkLabel(card,text="The rest of EthioMove is still running. A diagnostic report was saved to startup_error.txt.",
                         text_color=P["muted"],font=ctk.CTkFont(family=FONT,size=11),
                         wraplength=700,justify="left"
                         ).pack(anchor="w",padx=26,pady=(0,18))
            ctk.CTkButton(card,text="Return to overview",
                          command=lambda:self.show_page("Overview"),
                          fg_color=P["blue"],hover_color=P["nav2"]
                          ).pack(anchor="w",padx=26,pady=(0,26))
    def draw_map(self,cv):
        cv.delete("all"); w=max(cv.winfo_width(),500); h=max(cv.winfo_height(),280)
        for x in range(20,w,48):cv.create_line(x,20,x,h-15,fill="#EDF2F7")
        for y in range(20,h,48):cv.create_line(10,y,w-10,y,fill="#EDF2F7")
        cv.create_text(14,12,text="SCHEMATIC ROUTE · NOT TO SCALE",anchor="nw",fill="#8495A8",font=(FONT,8,"bold"))
        all_stops=self.db.get_stops()
        if len(all_stops)<2:return
        # Keep the overview lightweight: show a representative sample instead
        # of drawing hundreds of overlapping labels on every refresh.
        stops=all_stops[::max(1,(len(all_stops)+29)//30)]
        y=int(h*.56); xs=[int(50+i*(w-100)/(len(stops)-1)) for i in range(len(stops))]
        cv.create_line(xs[0],y,xs[-1],y,fill="#D7E3F0",width=13,capstyle="round")
        cv.create_line(xs[0],y,xs[-1],y,fill=P["blue"],width=3)
        for x,s in zip(xs,stops):
            cv.create_oval(x-8,y-8,x+8,y+8,fill="white",outline=P["blue"],width=3)
            cv.create_text(x,y+23,text=s,fill=P["ink"],font=(FONT,8,"bold"))
        active_vehicles=[v for v in self.sim.vehicles if v.get("status","Active")!="Inactive"]
        vehicles=active_vehicles[::max(1,(len(active_vehicles)+29)//30)]
        for i,v in enumerate(vehicles):
            x=int(50+v["position"]*(w-100)); yy=y-52-(i%2)*27
            cv.create_oval(x-10,yy-10,x+10,yy+10,fill=P["teal"],outline="white",width=2)
            cv.create_text(x,yy-19,text=v["name"],fill=P["teal"],font=(FONT,8,"bold"))
    def dashboard(self):
        role_title="Administrator control center" if self.user.get("role")=="admin" else "Your Addis Ababa journey starts here"
        self.heading(role_title,"EthioMove · Public transport information and journey tools")
        stats=tk.Frame(self.area,bg=P["bg"]); stats.pack(fill="x",pady=(0,15))
        active_count=sum(1 for v in self.sim.vehicles if v.get("status","Active")!="Inactive")
        vals=[("BUS ROUTES",len(self.db.get_routes()),P["blue"]),("NETWORK STOPS",len(self.db.get_stops()),P["teal"]),("ACTIVE BUSES",active_count,"#8065C7"),("ACCOUNT",self.user.get("role","user").upper(),P["amber"])]
        for i,(label,value,color) in enumerate(vals):
            c=tk.Frame(stats,bg="white",highlightthickness=1,highlightbackground=P["line"],padx=15,pady=13)
            tk.Label(c,text=label,bg="white",fg=P["muted"],font=(FONT,8,"bold")).pack(anchor="w")
            tk.Label(c,text=str(value),bg="white",fg=color,font=(FONT,21,"bold")).pack(anchor="w",pady=5)
            c.grid(row=0,column=i,sticky="nsew",padx=(0,10)); stats.grid_columnconfigure(i,weight=1)
        row=tk.Frame(self.area,bg=P["bg"]); row.pack(fill="both",expand=True)
        box=self.panel(row,"Network activity","Active bus positions · movement is simulated")
        box.pack(side="left",fill="both",expand=True,padx=(0,13))
        self.dashmap=tk.Canvas(box,bg="#FAFCFF",highlightthickness=0); self.dashmap.pack(fill="both",expand=True,padx=10,pady=10); self.draw_map(self.dashmap)
        right=tk.Frame(row,bg=P["bg"],width=240); right.pack(side="left",fill="y"); right.pack_propagate(False)
        quick=self.panel(right,"Quick actions"); quick.pack(fill="x",pady=(0,12))
        quick_actions=[("Plan a journey  →","Plan a trip"),("Compare journeys  →","Compare journeys"),("Open transport map  →","Live map"),("Check arrivals  →","Arrivals")]
        if self.user.get("role")=="admin": quick_actions += [("Manage buses  →","Fleet"),("Manage network data  →","Manage data"),("View reports  →","Reports")]
        for text,page in quick_actions:
            tk.Button(quick,text=text,anchor="w",bg="white",fg=P["blue"],relief="flat",font=(FONT,9,"bold"),padx=15,pady=11,command=lambda p=page:self.show_page(p)).pack(fill="x")
        note=self.panel(right,"Prototype status"); note.pack(fill="x")
        tk.Label(note,text="SIMULATION ACTIVE",bg="#E5F6F2",fg=P["teal"],font=(FONT,8,"bold"),padx=9,pady=6).pack(anchor="w",padx=14,pady=12)
        tk.Label(note,text="Bus movement and occupancy are simulated. No live GPS feed is connected.",bg="white",fg=P["muted"],wraplength=205,justify="left",font=(FONT,9)).pack(anchor="w",padx=14,pady=(0,14))
    def map_page(self):
        self.heading("Addis Ababa map","Satellite imagery or street-map tiles. Vehicle markers are simulated.")
        p=self.panel(self.area,"Addis Ababa · OpenStreetMap","Map requires an internet connection. Markers and route lines are approximate GTFS route data.")
        p.pack(fill="both",expand=True)
        self.addis_map=AddisMapView(p,self.db,self.sim)
        self.addis_map.pack(fill="both",expand=True,padx=8,pady=8)
    def planner(self):
        self.heading("Plan your journey","Select an origin and destination to find available bus routes.")
        p=self.panel(self.area,"Journey details","Results are calculated from the imported bus network."); p.pack(fill="x",pady=(0,14))
        form=tk.Frame(p,bg="white"); form.pack(fill="x",padx=16,pady=15)
        stops=self.db.get_stops(); self.start=tk.StringVar(value=stops[0] if stops else ""); self.end=tk.StringVar(value=stops[-1] if len(stops)>1 else "")
        for i,(label,var) in enumerate([("FROM",self.start),("TO",self.end)]):
            cell=tk.Frame(form,bg="white"); cell.grid(row=0,column=i,sticky="ew",padx=(0,14)); tk.Label(cell,text=label,bg="white",fg=P["muted"],font=(FONT,8,"bold")).pack(anchor="w",pady=(0,5)); ttk.Combobox(cell,textvariable=var,values=stops,state="readonly").pack(fill="x")
            form.grid_columnconfigure(i,weight=1)
        ttk.Button(form,text="Find routes",command=self.find_routes).grid(row=0,column=2,padx=5,pady=20)
        self.results=tk.Frame(self.area,bg=P["bg"]); self.results.pack(fill="both",expand=True); self.find_routes()
    def find_routes(self):
        if not hasattr(self, "results") or not self.results.winfo_exists():
            return
        origin, destination = self.start.get(), self.end.get()
        for widget in self.results.winfo_children():
            widget.destroy()
        tk.Label(self.results, text="Finding the best journeys…",
                 bg=P["bg"], fg=P["muted"], font=(FONT, 10, "bold")).pack(anchor="w", pady=12)

        result_queue = queue.Queue(maxsize=1)

        def worker():
            try:
                result_queue.put((self.journeys.search(origin, destination), None))
            except Exception as exc:
                result_queue.put(([], str(exc)))

        def poll_result():
            try:
                journeys, error = result_queue.get_nowait()
            except queue.Empty:
                if self.active and self.root.winfo_exists():
                    self.root.after(80, poll_result)
                return

            def display():
                if not self.active or self.page != "Plan a trip":
                    return
                if not hasattr(self, "results") or not self.results.winfo_exists():
                    return
                if self.start.get() != origin or self.end.get() != destination:
                    return
                for widget in self.results.winfo_children():
                    widget.destroy()
                if error:
                    tk.Label(self.results, text="Journey search failed: " + error,
                             bg=P["bg"], fg="#B54747").pack(anchor="w")
                    return
                if not journeys:
                    tk.Label(self.results, text="No journey found between these stops. Try another pair.",
                             bg=P["bg"], fg=P["muted"]).pack(anchor="w")
                    return
                tk.Label(self.results, text="Showing up to 20 of the best available options.",
                         bg=P["bg"], fg=P["muted"], font=(FONT, 9)).pack(anchor="w", pady=(0, 5))
                for index, journey in enumerate(journeys):
                    card = self.panel(self.results, "OPTION {} · {} TRANSFER(S)".format(
                        index + 1, journey["transfers"]))
                    card.pack(fill="x", pady=5)
                    row = tk.Frame(card, bg="white")
                    row.pack(fill="x", padx=15, pady=11)
                    left = tk.Frame(row, bg="white")
                    left.pack(side="left", fill="x", expand=True)
                    for leg in journey["legs"]:
                        tk.Label(left, text="{}: {} → {}".format(
                            leg["route"], leg["from"], leg["to"]), bg="white",
                            fg=P["ink"], font=(FONT, 10, "bold")).pack(anchor="w")
                        tk.Label(left, text="Via: {} · {} passenger level (simulated)".format(
                            " → ".join(leg["stops"]), leg["capacity"]), bg="white",
                            fg=P["muted"], font=(FONT, 8)).pack(anchor="w", pady=(1, 5))
                    tk.Label(row, text="{} min incl. waits | {:.2f} ETB estimate".format(
                        journey["minutes"], journey["fare"]), bg="white", fg=P["teal"],
                        font=(FONT, 10, "bold"), justify="right").pack(side="right")
            display()

        threading.Thread(target=worker, daemon=True).start()
        self.root.after(80, poll_result)

    def tree(self,parent,cols,heads):
        frame=tk.Frame(parent,bg="white",highlightthickness=1,highlightbackground=P["line"])
        frame.grid_rowconfigure(0,weight=1);frame.grid_columnconfigure(0,weight=1)
        t=ttk.Treeview(frame,columns=cols,show="headings")
        for c,h in zip(cols,heads):
            t.heading(c,text=h);t.column(c,width=150,anchor="w",stretch=True)
        ybar=ttk.Scrollbar(frame,orient="vertical",command=t.yview)
        xbar=ttk.Scrollbar(frame,orient="horizontal",command=t.xview)
        t.configure(yscrollcommand=ybar.set,xscrollcommand=xbar.set)
        t.grid(row=0,column=0,sticky="nsew");ybar.grid(row=0,column=1,sticky="ns")
        xbar.grid(row=1,column=0,sticky="ew")
        return frame,t
    def routes_page(self):
        routes=self.db.get_routes()
        self.heading("Route directory","All imported GTFS route directions. Click a column heading to sort ascending or descending.")
        codes={str(r.get("code") or r["name"].split(" ")[0]) for r in routes}
        summary=tk.Frame(self.area,bg=P["bg"]);summary.pack(fill="x",pady=(0,10))
        tk.Label(summary,text=f"{len(routes)} route directions  ·  {len(codes)} distinct bus route numbers",
                 bg=P["bg"],fg=P["blue"],font=(FONT,11,"bold")).pack(anchor="w")
        tk.Label(summary,text="Opposite directions may share the same bus route number; they are listed separately when GTFS provides separate direction records.",
                 bg=P["bg"],fg=P["muted"],font=(FONT,9)).pack(anchor="w",pady=(3,8))
        frame,t=self.tree(self.area,("code","name","distance","minutes","stops","best"),
            ("BUS NO.","ROUTE / DIRECTION","KM","EST. MIN","STOPS","BEST FOR"))
        frame.pack(fill="both",expand=True)
        t.column("code",width=90,stretch=False);t.column("name",width=310);t.column("distance",width=90,stretch=False)
        t.column("minutes",width=90,stretch=False);t.column("stops",width=100,stretch=False);t.column("best",width=220)
        fastest=min(routes,key=lambda x:x.get("minutes",10**9),default=None)
        cheapest=min(routes,key=lambda x:x.get("fare",10**9),default=None)
        shortest=min(routes,key=lambda x:x.get("distance_km",10**9),default=None)
        rows={}
        for r in routes:
            tags=[]
            if r is fastest:tags.append("fastest")
            if r is cheapest:tags.append("cheapest")
            if r is shortest:tags.append("shortest")
            labels=[]
            if r is fastest:labels.append("Fastest")
            if r is cheapest:labels.append("Lowest indicative fare")
            if r is shortest:labels.append("Shortest")
            iid=str(r["id"]);rows[iid]=r
            t.insert("","end",iid=iid,values=(r.get("code") or "—",r["name"],
                f'{float(r.get("distance_km") or 0):.2f}',r.get("minutes",0),len(r.get("stops",[])),
                " · ".join(labels) if labels else "—"),tags=tuple(tags))
        t.tag_configure("fastest",background="#E8F2FF")
        t.tag_configure("cheapest",foreground="#087F5B")
        t.tag_configure("shortest",font=(FONT,9,"bold"))
        directions={}
        for r in routes:directions.setdefault(str(r.get("code") or "—"),[]).append(r)
        sort_state={"column":None,"reverse":False}
        def sort_by(col):
            reverse=sort_state["reverse"] if sort_state["column"]==col else False
            reverse=not reverse;sort_state.update(column=col,reverse=reverse)
            def key(iid):
                r=rows[iid]
                if col=="code":
                    value=str(r.get("code") or "").strip()
                    try:return (0,int(value))
                    except ValueError:return (1,value.casefold())
                if col=="name":return r["name"].casefold()
                if col=="distance":return float(r.get("distance_km") or 0)
                if col=="minutes":return int(r.get("minutes") or 0)
                if col=="stops":return len(r.get("stops",[]))
                if col=="best":return (r is fastest,r is cheapest,r is shortest)
                return iid
            for pos,iid in enumerate(sorted(rows,key=key,reverse=reverse)):t.move(iid,"",pos)
        for col in ("code","name","distance","minutes","stops","best"):
            t.heading(col,command=lambda c=col:sort_by(c))
    def fleet_page(self):
        self.heading('Fleet overview','Vehicles and occupancy levels are generated by the local simulator.')
        grid=tk.Frame(self.area,bg=P['bg']); grid.pack(fill='x')
        for i,v in enumerate(self.sim.vehicles):
            c=self.panel(grid); c.grid(row=0,column=i,sticky='nsew',padx=(0,10))
            tk.Label(c,text='● SIMULATED VEHICLE',bg='white',fg=P['teal'],font=(FONT,8,'bold')).pack(anchor='w',padx=15,pady=(14,8))
            tk.Label(c,text=v['name'],bg='white',fg=P['ink'],font=(FONT,16,'bold')).pack(anchor='w',padx=15)
            route_record=next((r for r in self.db.get_routes() if r['name']==v.get('route')),None)
            if route_record:
                tk.Label(c,text='Route: {}'.format(route_record['name']),bg='white',fg=P['muted'],font=(FONT,9)).pack(anchor='w',padx=15,pady=(3,0))
                tk.Label(c,text='Route distance: {:.2f} km'.format(route_record.get('distance_km',0)),bg='white',fg=P['teal'],font=(FONT,10,'bold')).pack(anchor='w',padx=15,pady=(2,0))
            tk.Label(c,text='Route progress: {:.0%}'.format(v['position']),bg='white',fg=P['blue'],font=(FONT,10,'bold')).pack(anchor='w',padx=15,pady=5)
            tk.Label(c,text='Estimated occupancy: {}% · {}'.format(v['occupancy'],v['capacity_level']),bg='white',fg=P['ink'],font=(FONT,9,'bold')).pack(anchor='w',padx=15,pady=(2,14))
            grid.grid_columnconfigure(i,weight=1)
        tk.Label(self.area,text='Occupancy changes in the simulation. It is not measured passenger data.',bg=P['bg'],fg=P['amber'],font=(FONT,9,'bold')).pack(anchor='w',pady=12)
    def fares_page(self):
        self.heading("Fare guide","Displayed fare amounts are for this project and may differ from operator prices.")
        for r in self.db.get_routes():
            c=self.panel(self.area);c.pack(fill="x",pady=5);tk.Label(c,text=r["name"],bg="white",fg=P["ink"],font=(FONT,10,"bold")).pack(side="left",padx=15,pady=14);tk.Label(c,text=f'{r["fare"]:.2f} ETB',bg="white",fg=P["teal"],font=(FONT,10,"bold")).pack(side="right",padx=15)
    def assistant_page(self):
        self.heading("Journey assistant","Groq AI is optional. Set GROQ_API_KEY to enable it; the offline assistant works without a key.")
        p=self.panel(self.area,"Chat with EthioMove");p.pack(fill="both",expand=True)
        self.chat=tk.Text(p,wrap="word",state="disabled",font=(FONT,10),bg="#FAFCFE",bd=0,padx=15,pady=12);self.chat.pack(fill="both",expand=True,padx=10,pady=10)
        row=tk.Frame(p,bg="white");row.pack(fill="x",padx=12,pady=(0,12));self.entry=tk.Entry(row,font=(FONT,10));self.entry.pack(side="left",fill="x",expand=True,ipady=9,padx=(0,8));self.entry.bind("<Return>",lambda e:self.reply());ttk.Button(row,text="Send",command=self.reply).pack(side="right")
        self.add_chat("EthioMove","Hello! Ask about routes, stops, fares, journey planning or app features.")
    def add_chat(self,who,msg):
        self.chat.configure(state="normal");self.chat.insert("end",who+"\n"+msg+"\n\n");self.chat.configure(state="disabled");self.chat.see("end")
    def reply(self):
        q=self.entry.get().strip()
        if not q:return
        self.entry.delete(0,'end'); self.add_chat('YOU',q)
        answer = self.assistant.answer_api(q)
        if answer:
            mode_note = ""
        else:
            answer = self.assistant.answer_offline(q)
            reason = getattr(self.assistant, "last_error", None)
            mode_note = ("\n\nAI mode unavailable: " + reason + " Showing the built-in offline answer.") if reason else "\n\nUsing the built-in offline assistant."
        self.add_chat("ETHIOMOVE", answer + mode_note + "\n\nReminder: bus locations and occupancy are simulated, not live.")
    def analytics_page(self):
        self.heading("Network analytics", "Network statistics calculated from the imported GTFS bus data.")
        data = self.analytics.snapshot(self.sim.vehicles)

        cards = tk.Frame(self.area, bg=P["bg"])
        cards.pack(fill="x", pady=(0, 15))
        metrics = [
            ("BUS ROUTES", data["route_count"], P["blue"]),
            ("NETWORK STOPS", data["stop_count"], P["teal"]),
            ("BUSES", data["vehicle_count"], "#8065C7"),
            ("AVERAGE FARE", f'{data["average_fare"]:.2f} ETB', P["amber"]),
        ]
        for i, (label, value, color) in enumerate(metrics):
            card = tk.Frame(cards, bg="white", highlightthickness=1,
                            highlightbackground=P["line"], padx=15, pady=13)
            tk.Label(card, text=label, bg="white", fg=P["muted"],
                     font=(FONT, 8, "bold")).pack(anchor="w")
            tk.Label(card, text=str(value), bg="white", fg=color,
                     font=(FONT, 18, "bold")).pack(anchor="w", pady=6)
            card.grid(row=0, column=i, sticky="nsew", padx=(0, 10))
            cards.grid_columnconfigure(i, weight=1)

        lower = tk.Frame(self.area, bg=P["bg"])
        lower.pack(fill="both", expand=True)
        occupancy = self.panel(lower, "Simulated passenger levels",
                               "Counts are generated by the local bus simulator.")
        occupancy.pack(side="left", fill="both", expand=True, padx=(0, 12))
        for level, count_value in data["capacity_levels"].items():
            line = tk.Frame(occupancy, bg="white")
            line.pack(fill="x", padx=16, pady=9)
            tk.Label(line, text=level, bg="white", fg=P["ink"],
                     font=(FONT, 10, "bold")).pack(side="left")
            tk.Label(line, text=str(count_value), bg="white", fg=P["teal"],
                     font=(FONT, 12, "bold")).pack(side="right")

        routes = self.panel(lower, "Route summary",
                            "Routes ordered by journey duration.")
        routes.pack(side="left", fill="both", expand=True)
        for route in data["routes"]:
            tk.Label(routes,
                     text=f'{route["name"]}  ·  {route["minutes"]} min  ·  {route["fare"]:.2f} ETB estimate',
                     bg="white", fg=P["ink"], font=(FONT, 9),
                     anchor="w").pack(fill="x", padx=15, pady=7)

    def admin_page(self):
        if self.user.get('role') != 'admin':
            messagebox.showerror('Access denied','Administrator access is required.')
            self.show_page('Overview'); return
        self.heading("Manage data","Manage the local GTFS-based network and simulated fleet.")
        bar=tk.Frame(self.area,bg=P["bg"]);bar.pack(fill="x",pady=(0,10))
        for label,fn in [("Import GTFS 2026",self.import_gtfs),("＋ Add route",self.route_dialog),("Edit route",self.edit_route),("Delete route",self.delete_route),("＋ Add stop",self.add_stop),("Delete stop",self.delete_stop),("＋ Add vehicle",self.add_vehicle),("Edit vehicle",self.edit_vehicle_admin),("Delete vehicle",self.delete_vehicle_admin)]:ttk.Button(bar,text=label,command=fn).pack(side="left",padx=(0,6))
        f,self.admin_tree=self.tree(self.area,("name","stops","minutes","wait","fare","capacity"),("ROUTE","STOPS","TRAVEL","WAIT","FARE ETB","LEVEL"));f.pack(fill="both",expand=True)
        p=self.panel(self.area,"Network stops");p.pack(fill="x",pady=(10,0));self.stop_list=tk.Listbox(p,height=3,exportselection=False,font=(FONT,9),bd=0);self.stop_list.pack(fill="x",padx=12,pady=8);self.refresh_admin()
    def refresh_admin(self):
        if not hasattr(self,"admin_tree") or not self.admin_tree.winfo_exists():return
        for x in self.admin_tree.get_children():self.admin_tree.delete(x)
        for r in self.db.get_routes():self.admin_tree.insert("","end",iid=str(r["id"]),values=(r["name"]," → ".join(r["stops"]),r["minutes"],r["wait"],r["fare"],r["capacity"]))
        self.stop_list.delete(0,"end")
        for s in self.db.get_stops():self.stop_list.insert("end",s)
    def route_dialog(self,r=None):
        w=tk.Toplevel(self.root);w.title("Edit route" if r else "Add route");w.configure(bg=P["bg"]);w.transient(self.root);w.grab_set();fields={}
        defaults={"name":r["name"] if r else "","stops":", ".join(r["stops"]) if r else "","minutes":str(r["minutes"]) if r else "30","wait":str(r["wait"]) if r else "5","capacity":r["capacity"] if r else "Moderate","fare":str(r["fare"]) if r else "20"}
        for i,(label,key) in enumerate([("Route name","name"),("Stops (comma separated)","stops"),("Journey minutes","minutes"),("Waiting minutes","wait"),("Passenger level","capacity"),("Estimated fare ETB","fare")]):
            tk.Label(w,text=label,bg=P["bg"],fg=P["ink"],font=(FONT,9,"bold")).grid(row=i,column=0,padx=12,pady=7,sticky="w");e=tk.Entry(w,width=32);e.insert(0,defaults[key]);e.grid(row=i,column=1,padx=12,pady=7);fields[key]=e
        def save():
            try:
                stops=[x.strip() for x in fields["stops"].get().split(",") if x.strip()]
                missing=[x for x in stops if x.casefold() not in [s.casefold() for s in self.db.get_stops()]]
                if missing:raise ValueError("Add these stops first: "+", ".join(missing))
                self.db.save_route(r["id"] if r else None,fields["name"].get(),stops,int(fields["minutes"].get()),int(fields["wait"].get()),fields["capacity"].get(),float(fields["fare"].get()));w.destroy();self.refresh_admin()
            except Exception as ex:messagebox.showerror("Cannot save route",str(ex),parent=w)
        ttk.Button(w,text="Save route",command=save).grid(row=6,column=1,padx=12,pady=12,sticky="e")
    def add_vehicle(self):
        routes=[r["name"] for r in self.db.get_routes()]
        if not routes: messagebox.showinfo("No routes","Create a route first."); return
        name=simpledialog.askstring("Add vehicle","Enter bus number/name:",parent=self.root)
        if not name:return
        route=simpledialog.askstring("Assign route","Enter one of these route names:\n"+", ".join(routes),initialvalue=routes[0],parent=self.root)
        if not route:return
        if route not in routes:messagebox.showerror("Invalid route","Choose a route from the current route directory."); return
        try:self.db.save_vehicle(None,name,route); messagebox.showinfo("Vehicle saved","Vehicle added to SQLite. Restart the app to refresh simulated vehicles and map markers.")
        except Exception as ex:messagebox.showerror("Cannot add vehicle",str(ex))
    def edit_vehicle_admin(self):
        vehicles=self.db.get_vehicles()
        if not vehicles:messagebox.showinfo("Fleet","No vehicles in database."); return
        names=[v["name"] for v in vehicles]
        old=simpledialog.askstring("Edit vehicle","Enter the exact vehicle name:\n"+", ".join(names),parent=self.root)
        if not old:return
        record=next((v for v in vehicles if v["name"]==old),None)
        if not record:messagebox.showerror("Vehicle not found","Choose an exact name from the list."); return
        name=simpledialog.askstring("Vehicle name","New vehicle name:",initialvalue=record["name"],parent=self.root)
        if not name:return
        routes=[r["name"] for r in self.db.get_routes()]
        route=simpledialog.askstring("Assign route","Enter a route name:\n"+", ".join(routes),initialvalue=record["route"],parent=self.root)
        if not route:return
        if route not in routes:messagebox.showerror("Invalid route","Choose a route from the current route directory."); return
        try:self.db.save_vehicle(old,name,route); messagebox.showinfo("Vehicle updated","Saved. Restart the app to refresh the simulator and map markers.")
        except Exception as ex:messagebox.showerror("Cannot update vehicle",str(ex))

    def delete_vehicle_admin(self):
        vehicles=self.db.get_vehicles()
        if not vehicles:messagebox.showinfo("Fleet","No vehicles in database."); return
        names=[v["name"] for v in vehicles]
        name=simpledialog.askstring("Delete vehicle","Enter vehicle name:\n"+", ".join(names),parent=self.root)
        if name and name in names and messagebox.askyesno("Confirm","Delete "+name+"?"):
            self.db.delete_vehicle(name); messagebox.showinfo("Fleet","Vehicle removed from SQLite. Restart the app to refresh simulated vehicles and map markers.")

    def selected_route(self):
        sel=self.admin_tree.selection()
        if not sel:messagebox.showinfo("Select route","Choose a route first.");return None
        return next((r for r in self.db.get_routes() if r["id"]==int(sel[0])),None)
    def edit_route(self):
        r=self.selected_route()
        if r:self.route_dialog(r)
    def delete_route(self):
        r=self.selected_route()
        if r and messagebox.askyesno("Confirm",f'Delete {r["name"]}?'):self.db.delete_route(r["id"]);self.refresh_admin()
    def add_stop(self):
        s=simpledialog.askstring("Add stop","Enter stop name:",parent=self.root)
        if s:
            try:self.db.add_stop(s);self.refresh_admin()
            except Exception as ex:messagebox.showerror("Cannot add stop",str(ex))
    def delete_stop(self):
        sel=self.stop_list.curselection()
        if not sel:messagebox.showinfo("Select stop","Choose a stop first.");return
        s=self.stop_list.get(sel[0])
        if messagebox.askyesno("Confirm",f"Delete {s}?"):
            try:self.db.delete_stop(s);self.refresh_admin()
            except Exception as ex:messagebox.showerror("Cannot delete stop",str(ex))
    def logout(self):
        if not messagebox.askyesno("Logout","Sign out of EthioMove and return to the login screen?",parent=self.root):return
        self.active=False
        try:
            from auth import authenticate
            user=authenticate(self.root)
            if not user:
                self.root.destroy();return
            for widget in self.root.winfo_children():widget.destroy()
            app=EthioMoveApp(self.root,user);self.root.app=app
        except Exception:
            details=traceback.format_exc()
            messagebox.showerror("Login failed",details,parent=self.root)
            self.root.destroy()

    def _tick(self):
        if not self.active:return
        if self.page=="Overview" and hasattr(self,"dashmap") and self.dashmap.winfo_exists():self.draw_map(self.dashmap)
        if self.page=="Live map" and hasattr(self,"addis_map") and self.addis_map.winfo_exists():self.addis_map.refresh_positions()
        self.sim.advance();self.capacity.advance();self.root.after(4000,self._tick)

    def import_gtfs(self):
        if not messagebox.askyesno("Import GTFS 2026","Replace local route and stop records with published GTFS bus data? The fleet will use one bus per route direction up to 15 km and two above 15 km."): return
        try:
            result=import_bus_feed(self.db)
            self.sim=VehicleSimulator(self.db.get_vehicles()); self.capacity=CapacityDemo(self.sim.vehicles)
            self.journeys=JourneyEngine(self.db); self.analytics=Analytics(self.db)
            messagebox.showinfo("Import complete",str(result["routes"])+" routes, "+str(result["stops"])+" stops, "+str(result["vehicles"])+" simulated vehicles. "+result["attribution"])
            self.show_page("Manage data")
        except Exception as ex: messagebox.showerror("GTFS import failed",str(ex))

if __name__ == "__main__":
    from pathlib import Path
    import traceback

    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    root = ctk.CTk()
    root.title("EthioMove | Urban Mobility")
    root.geometry("1380x860")
    root.minsize(1100, 720)
    root.configure(fg_color=P["bg"])

    error_file = Path(__file__).resolve().with_name("startup_error.txt")
    startup_log = Path(__file__).resolve().with_name("startup_trace.txt")

    def trace_startup(message):
        try:
            with startup_log.open("a", encoding="utf-8") as log:
                log.write(message + "\n")
        except OSError:
            pass

    def report_startup_error(title, details):
        trace_startup("ERROR: " + title)
        try:
            error_file.write_text(title + "\n\n" + details, encoding="utf-8")
        except OSError:
            pass

    startup_panel = ctk.CTkFrame(root, fg_color=P["bg"], corner_radius=0)
    startup_panel.pack(fill="both", expand=True)

    logo_canvas=tk.Canvas(startup_panel,width=72,height=72,bg=P["bg"],highlightthickness=0)
    logo_canvas.pack(pady=(220,18))
    logo_canvas.create_oval(5,5,67,67,fill=P["blue"],outline="")
    logo_canvas.create_line(18,38,30,38,39,25,51,49,fill="white",width=4,smooth=True)
    logo_canvas.create_oval(14,34,22,42,fill="white",outline="")
    logo_canvas.create_oval(47,45,55,53,fill="white",outline="")
    ctk.CTkLabel(
        startup_panel, text="EthioMove", text_color=P["ink"],
        font=ctk.CTkFont(family=FONT, size=28, weight="bold")
    ).pack()
    ctk.CTkLabel(
        startup_panel, text="Preparing secure sign-in...",
        text_color=P["muted"], font=ctk.CTkFont(family=FONT, size=12)
    ).pack(pady=(8, 0))

    def show_error_screen(title, details):
        report_startup_error(title, details)
        for widget in root.winfo_children():
            widget.destroy()

        panel = ctk.CTkFrame(root, fg_color=P["white"], corner_radius=18)
        panel.pack(fill="both", expand=True, padx=70, pady=60)
        ctk.CTkLabel(
            panel, text="EthioMove could not start",
            text_color="#B54747",
            font=ctk.CTkFont(family=FONT, size=22, weight="bold")
        ).pack(anchor="w", padx=28, pady=(28, 10))
        ctk.CTkLabel(
            panel,
            text=title + "\n\nDetails saved in:\n" + str(error_file),
            text_color=P["muted"], justify="left",
            font=ctk.CTkFont(family=FONT, size=12)
        ).pack(anchor="w", padx=28, pady=(0, 24))
        ctk.CTkButton(
            panel, text="Close EthioMove", command=root.destroy,
            fg_color=P["nav"], hover_color=P["nav2"]
        ).pack(anchor="w", padx=28, pady=(0, 28))

    def start_application(user):
        try:
            trace_startup("Creating dashboard.")
            startup_panel.destroy()
            app = EthioMoveApp(root, user)
            root.app = app
            trace_startup("Dashboard initialized successfully.")
        except Exception:
            details = traceback.format_exc()
            show_error_screen("Dashboard initialization failed", details)

    def launch_authentication():
        try:
            trace_startup("Checking local accounts.")
            if count_users() == 0:
                if not create_first_admin(root):
                    trace_startup("Initial administrator setup cancelled.")
                    root.destroy()
                    return

            trace_startup("Opening login dialog.")
            user = authenticate(root)
            if not user:
                trace_startup("Login cancelled or no user returned.")
                root.destroy()
                return

            trace_startup("Authentication succeeded.")
            root.after(150, lambda: start_application(user))
        except Exception:
            show_error_screen(
                "Authentication or startup failed",
                traceback.format_exc()
            )

    def handle_callback_exception(exc_type, exc_value, exc_tb):
        details = "".join(
            traceback.format_exception(exc_type, exc_value, exc_tb)
        )
        show_error_screen("Unexpected Tkinter callback error", details)

    root.report_callback_exception = handle_callback_exception

    trace_startup("Application starting.")
    trace_startup("Scheduling authentication.")
    root.after(150, launch_authentication)

    # Enter Tk's main event loop before showing the modal login window.
    trace_startup("Entering Tk main event loop.")
    root.mainloop()
    trace_startup("Application closed.")
