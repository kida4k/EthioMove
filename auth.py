"""Simple local account authentication for EthioMove."""
import hashlib, hmac, os, secrets, sqlite3
from pathlib import Path
DB = Path(__file__).with_name("ethiomove.db")

def _hash(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 240000)
    return salt.hex(), digest.hex()

def setup():
    with sqlite3.connect(DB) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY, username TEXT UNIQUE COLLATE NOCASE NOT NULL,
            full_name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin','user')),
            salt TEXT NOT NULL, password_hash TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")

def count_users():
    setup()
    with sqlite3.connect(DB) as con: return con.execute("SELECT COUNT(*) FROM users").fetchone()[0]

def create_user(username, password, full_name, email, phone, role="user"):
    setup()
    username, full_name = username.strip(), full_name.strip()
    if len(username) < 3 or len(password) < 8 or not full_name or not email.strip() or not phone.strip():
        raise ValueError("Enter all details. Username must be 3+ characters and password 8+ characters.")
    if role not in ("admin","user"): raise ValueError("Invalid account role.")
    salt, digest = _hash(password)
    with sqlite3.connect(DB) as con:
        con.execute("INSERT INTO users(username,full_name,email,phone,role,salt,password_hash) VALUES(?,?,?,?,?,?,?)",
                    (username,full_name,email.strip(),phone.strip(),role,salt,digest))

def verify(username, password):
    setup()
    with sqlite3.connect(DB) as con:
        row = con.execute("SELECT id,username,full_name,role,salt,password_hash FROM users WHERE username=?",
                          (username.strip(),)).fetchone()
    if not row: return None
    _, digest = _hash(password, bytes.fromhex(row[4]))
    if not hmac.compare_digest(digest,row[5]): return None
    return {"id":row[0],"username":row[1],"full_name":row[2],"role":row[3]}

def authenticate(root):
    """Show a modal sign-in dialog and return the authenticated user or None."""
    import tkinter as tk
    from tkinter import messagebox
    import customtkinter as ctk

    setup()
    result = {"user": None}
    win = ctk.CTkToplevel(root)
    win.title("EthioMove | Sign in")
    win.geometry("480x690")
    win.resizable(False, False)
    win.configure(fg_color="#F3F6FA")
    win.transient(root)
    win.grab_set()
    win.protocol("WM_DELETE_WINDOW", win.destroy)

    brand = ctk.CTkFrame(win, fg_color="#14263D", corner_radius=0, height=150)
    brand.pack(fill="x")
    brand.pack_propagate(False)
    ctk.CTkLabel(brand, text="E", width=52, height=52, corner_radius=15,
                 fg_color="#3478F6", text_color="white",
                 font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold")
                 ).pack(pady=(22, 8))
    ctk.CTkLabel(brand, text="ETHIOMOVE", text_color="white",
                 font=ctk.CTkFont(family="Segoe UI", size=19, weight="bold")
                 ).pack()
    ctk.CTkLabel(win, text="Public transport, made easier",
                 text_color="#738397",
                 font=ctk.CTkFont(family="Segoe UI", size=11)
                 ).pack(pady=(18, 12))

    form = ctk.CTkFrame(win, fg_color="white", corner_radius=18)
    form.pack(fill="x", padx=34, pady=4)
    ctk.CTkLabel(form, text="Welcome back", text_color="#192D45",
                 font=ctk.CTkFont(family="Segoe UI", size=21, weight="bold")
                 ).pack(anchor="w", padx=24, pady=(22, 3))
    ctk.CTkLabel(form, text="Sign in to your EthioMove workspace",
                 text_color="#738397",
                 font=ctk.CTkFont(family="Segoe UI", size=10)
                 ).pack(anchor="w", padx=24, pady=(0, 18))

    ctk.CTkLabel(form, text="USERNAME", text_color="#526579",
                 font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")
                 ).pack(anchor="w", padx=24)
    username = ctk.CTkEntry(form, height=42, placeholder_text="Enter your username",
                            corner_radius=9, border_color="#DCE5EF")
    username.pack(fill="x", padx=24, pady=(5, 14))
    ctk.CTkLabel(form, text="PASSWORD", text_color="#526579",
                 font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")
                 ).pack(anchor="w", padx=24)
    password = ctk.CTkEntry(form, height=42, show="•",
                            placeholder_text="Enter your password",
                            corner_radius=9, border_color="#DCE5EF")
    password.pack(fill="x", padx=24, pady=(5, 8))
    password_visible = {"value": False}
    def toggle_password():
        password_visible["value"] = not password_visible["value"]
        password.configure(show="" if password_visible["value"] else "•")
        reveal.configure(text="Hide" if password_visible["value"] else "Show")
    reveal = ctk.CTkButton(form, text="Show", width=64, height=26,
                           fg_color="transparent", hover_color="#EEF3F8",
                           text_color="#3478F6", command=toggle_password)
    reveal.pack(anchor="e", padx=22, pady=(0, 4))
    msg = ctk.CTkLabel(form, text="", text_color="#C04444",
                       font=ctk.CTkFont(family="Segoe UI", size=10))
    msg.pack(anchor="w", padx=24, pady=(0, 2))

    def submit(event=None):
        try:
            user = verify(username.get(), password.get())
        except Exception as exc:
            msg.configure(text="Sign-in could not be completed: " + str(exc))
            return
        if not user:
            msg.configure(text="Incorrect username or password.")
            password.delete(0, "end")
            password.focus_set()
            return
        result["user"] = user
        win.grab_release()
        win.destroy()

    ctk.CTkButton(form, text="SIGN IN", height=46, corner_radius=10,
                  fg_color="#3478F6", hover_color="#2864D6",
                  font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                  command=submit).pack(fill="x", padx=24, pady=(10, 22))
    password.bind("<Return>", submit)

    def register():
        dialog = ctk.CTkToplevel(win)
        dialog.title("Create passenger account")
        dialog.geometry("450x650")
        dialog.resizable(False, False)
        dialog.transient(win)
        dialog.grab_set()
        fields = {}
        ctk.CTkLabel(dialog, text="Create passenger account",
                     font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold")
                     ).pack(anchor="w", padx=24, pady=(24, 12))
        for label, key, secret in [
            ("Full name", "name", False), ("Username", "username", False),
            ("Email", "email", False), ("Phone", "phone", False),
            ("Password (8+ characters)", "password", True)
        ]:
            ctk.CTkLabel(dialog, text=label, anchor="w").pack(fill="x", padx=24, pady=(9, 3))
            entry = ctk.CTkEntry(dialog, height=38, show="•" if secret else "")
            entry.pack(fill="x", padx=24)
            fields[key] = entry
            if secret:
                visible = {"value": False}
                def toggle(entry=entry, visible=visible, button=None):
                    visible["value"] = not visible["value"]
                    entry.configure(show="" if visible["value"] else "•")
                    button.configure(text="Hide" if visible["value"] else "Show")
                reveal = ctk.CTkButton(dialog, text="Show", width=64, height=24,
                    fg_color="transparent", text_color="#3478F6",
                    command=lambda e=entry, v=visible: toggle(e, v, reveal_button))
                reveal.pack(anchor="e", padx=24)
                reveal_button = reveal

        def save():
            try:
                create_user(fields["username"].get(), fields["password"].get(),
                            fields["name"].get(), fields["email"].get(),
                            fields["phone"].get(), "user")
                messagebox.showinfo("Account created", "You can now sign in.", parent=dialog)
                dialog.grab_release()
                dialog.destroy()
            except Exception as exc:
                messagebox.showerror("Registration", str(exc), parent=dialog)

        ctk.CTkButton(dialog, text="Create account", command=save,
                      height=42).pack(fill="x", padx=24, pady=22)

    ctk.CTkButton(win, text="CREATE A PASSENGER ACCOUNT",
                  fg_color="transparent", text_color="#3478F6",
                  hover_color="#E7EFFB", command=register
                  ).pack(fill="x",padx=48,pady=(8,18))
    win.update_idletasks()
    x = max(0, (win.winfo_screenwidth() - win.winfo_width()) // 2)
    y = max(0, (win.winfo_screenheight() - win.winfo_height()) // 2)
    win.geometry(f"+{x}+{y}")
    username.focus_set()
    win.wait_window()
    return result["user"]

def create_first_admin(root):
    import tkinter as tk
    from tkinter import ttk, messagebox
    win=tk.Toplevel(root);win.title("Create first administrator");win.geometry("430x500");win.configure(bg="#F3F6FA");win.grab_set()
    tk.Label(win,text="INITIAL ADMIN SETUP",bg="#14263D",fg="white",font=("Segoe UI",15,"bold"),pady=18).pack(fill="x")
    fields={}
    for label,key,secret in [("Full name","name",False),("Username","username",False),("Email","email",False),("Phone","phone",False),("Password (8+ characters)","password",True)]:
        tk.Label(win,text=label,bg="#F3F6FA",fg="#192D45").pack(anchor="w",padx=24,pady=(12,2))
        e=tk.Entry(win,width=40,show="•" if secret else "");e.pack(padx=24,ipady=6);fields[key]=e
        if secret:
            visible={"value":False}
            def toggle_password(entry=e,state=visible,button=None):
                state["value"]=not state["value"]
                entry.configure(show="" if state["value"] else "•")
                button.configure(text="Hide" if state["value"] else "Show")
            reveal=ttk.Button(win,text="Show",command=lambda entry=e,state=visible:toggle_password(entry,state,reveal))
            reveal.pack(anchor="e",padx=24,pady=(2,0))
    result={"ok":False}
    def save():
        try:
            create_user(fields["username"].get(),fields["password"].get(),fields["name"].get(),fields["email"].get(),fields["phone"].get(),"admin")
            result["ok"]=True;win.destroy()
        except Exception as ex:messagebox.showerror("Admin setup",str(ex),parent=win)
    ttk.Button(win,text="Create administrator",command=save).pack(pady=20)
    win.wait_window();return result["ok"]
