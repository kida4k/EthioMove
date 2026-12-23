"""Simple local account authentication for EthioMove."""
import hashlib, hmac, os, secrets, sqlite3
from pathlib import Path
DB = Path(os.environ.get("ETHIOMOVE_DB_PATH", str(Path(__file__).with_name("ethiomove.db")))).expanduser()

def _hash(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 240000)
    return salt.hex(), digest.hex()

def setup():
    DB.parent.mkdir(parents=True, exist_ok=True)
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
    import tkinter as tk
    from tkinter import ttk, messagebox
    setup()
    result = {"user":None}
    win=tk.Toplevel(root); win.title("EthioMove | Sign in"); win.geometry("440x520"); win.resizable(False,False)
    win.configure(bg="#F3F6FA"); win.grab_set()
    tk.Label(win,text="ETHIOMOVE",bg="#14263D",fg="white",font=("Segoe UI",19,"bold"),pady=22).pack(fill="x")
    tk.Label(win,text="Public transport, made easier",bg="#F3F6FA",fg="#738397",font=("Segoe UI",10)).pack(pady=(20,12))
    form=tk.Frame(win,bg="white",padx=28,pady=24,highlightthickness=1,highlightbackground="#E3EAF2");form.pack(fill="x",padx=28)
    tk.Label(form,text="SIGN IN",bg="white",fg="#192D45",font=("Segoe UI",15,"bold")).pack(anchor="w",pady=(0,16))
    tk.Label(form,text="Username",bg="white",fg="#526579").pack(anchor="w")
    username=tk.Entry(form,font=("Segoe UI",11),bd=1,relief="solid");username.pack(fill="x",ipady=8,pady=(4,12))
    tk.Label(form,text="Password",bg="white",fg="#526579").pack(anchor="w")
    password=tk.Entry(form,show="•",font=("Segoe UI",11),bd=1,relief="solid");password.pack(fill="x",ipady=8,pady=(4,15))
    msg=tk.Label(form,text="",bg="white",fg="#C04444",font=("Segoe UI",9));msg.pack(anchor="w")
    def submit():
        u=verify(username.get(),password.get())
        if not u: msg.config(text="Incorrect username or password."); return
        result["user"]=u;win.destroy()
    ttk.Button(form,text="Sign in",command=submit).pack(fill="x",pady=(10,0))
    def register():
        dialog=tk.Toplevel(win);dialog.title("Create passenger account");dialog.configure(bg="#F3F6FA");dialog.transient(win);dialog.grab_set()
        fields={}
        for label,key in [("Full name","name"),("Username","username"),("Email","email"),("Phone","phone"),("Password (8+ characters)","password")]:
            tk.Label(dialog,text=label,bg="#F3F6FA",fg="#192D45").pack(anchor="w",padx=18,pady=(9,2))
            e=tk.Entry(dialog,width=38,show="•" if key=="password" else "");e.pack(padx=18,ipady=5);fields[key]=e
        def save():
            try:
                create_user(fields["username"].get(),fields["password"].get(),fields["name"].get(),fields["email"].get(),fields["phone"].get(),"user")
                messagebox.showinfo("Account created","You can now sign in.",parent=dialog);dialog.destroy()
            except Exception as ex:messagebox.showerror("Registration",str(ex),parent=dialog)
        ttk.Button(dialog,text="Create account",command=save).pack(pady=16)
    ttk.Button(win,text="Create a passenger account",command=register).pack(pady=18)
    username.focus_set();win.wait_window()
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
    result={"ok":False}
    def save():
        try:
            create_user(fields["username"].get(),fields["password"].get(),fields["name"].get(),fields["email"].get(),fields["phone"].get(),"admin")
            result["ok"]=True;win.destroy()
        except Exception as ex:messagebox.showerror("Admin setup",str(ex),parent=win)
    ttk.Button(win,text="Create administrator",command=save).pack(pady=20)
    win.wait_window();return result["ok"]
