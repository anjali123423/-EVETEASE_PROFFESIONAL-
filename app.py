import os, sqlite3, secrets
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, send_file
from werkzeug.security import generate_password_hash, check_password_hash
import qrcode
from io import BytesIO

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
DB = os.path.join(os.path.dirname(__file__), "eventease.db")

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c


def init_db():
    c = db()

    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'user',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS events(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        category TEXT NOT NULL,
        description TEXT NOT NULL,
        event_date TEXT NOT NULL,
        event_time TEXT NOT NULL,
        venue TEXT NOT NULL,
        city TEXT NOT NULL,
        price REAL NOT NULL,
        seats INTEGER NOT NULL,
        image TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS bookings(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        event_id INTEGER NOT NULL,
        qty INTEGER NOT NULL,
        total REAL NOT NULL,
        status TEXT NOT NULL DEFAULT 'Confirmed',
        payment_status TEXT NOT NULL DEFAULT 'Paid (Test)',
        ref TEXT UNIQUE NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(event_id) REFERENCES events(id)
    );
    """)

    if not c.execute("SELECT id FROM users WHERE role='admin'").fetchone():
        c.execute(
            "INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
            ("EventEase Admin", "admin@eventease.com",
             generate_password_hash("Admin@123"), "admin")
        )

    samples = [
        ("Pune Music Festival","Music","Live music and food stalls.","2027-01-15","18:00","Mahalaxmi Lawns","Pune",499,250,""),
        ("Startup & Tech Meetup","Technology","Meet founders and developers.","2027-02-05","10:00","Baner Business Hub","Pune",299,120,""),
        ("Art & Craft Workshop","Workshop","Creative workshop.","2027-02-20","11:00","Koregaon Park Studio","Pune",399,40,""),
        ("Digital Marketing Summit","Business","Learn digital marketing.","2027-03-05","09:30","JW Marriott","Pune",599,200,""),
        ("Food Carnival 2027","Food Festival","Explore delicious food.","2027-03-15","16:00","FC Road","Pune",199,500,""),
        ("National Coding Hackathon","Technology","Build software solutions.","2027-03-25","09:00","COEP Tech Campus","Pune",199,150,""),
        ("Photography Masterclass","Workshop","Learn photography.","2027-04-05","10:00","Baner Studio","Pune",499,50,""),
        ("Spring Dance Festival","Dance","Dance performances.","2027-04-15","17:00","Ganesh Kala Krida","Pune",349,300,""),
        ("Entrepreneurship Expo","Business","Explore business opportunities.","2027-04-25","10:00","Auto Cluster","Pune",299,250,""),
        ("College Sports Championship","Sports","Inter-college sports competition.","2027-05-05","08:00","Balewadi Stadium","Pune",99,500,""),
        ("AI Innovation Conference","Technology","Explore artificial intelligence.","2027-05-15","09:00","Hyatt Pune","Pune",799,200,""),
        ("Summer Food Festival","Food Festival","Street food and entertainment.","2027-05-25","17:00","Koregaon Park","Pune",249,400,""),
        ("Career Guidance Seminar","Education","Career guidance from experts.","2027-06-05","10:00","Pune University","Pune",149,180,""),
        ("Yoga & Wellness Day","Wellness","Yoga and meditation.","2027-06-15","07:00","Osho Garden","Pune",199,100,""),
        ("Monsoon Music Night","Music","Live music evening.","2027-06-25","18:30","Amanora Mall","Pune",599,300,""),
        ("Web Development Bootcamp","Education","Learn web development.","2027-07-05","09:00","Hinjawadi IT Park","Pune",499,100,""),
        ("Traditional Cultural Fest","Cultural","Celebrate Indian culture.","2027-07-15","16:00","Sawai Gandharva Hall","Pune",299,350,""),
        ("Robotics Exhibition","Technology","Robotics demonstrations.","2027-07-25","10:00","Science Park","Pune",199,200,""),
        ("Marathon 2027","Sports","Community running event.","2027-08-05","06:00","Pune Racecourse","Pune",299,1000,""),
        ("Independence Day Celebration","Cultural","Music and performances.","2027-08-15","09:00","Shaniwar Wada","Pune",99,500,""),
        ("Photography Exhibition","Art","Creative photography exhibition.","2027-08-25","11:00","Kelkar Museum","Pune",149,150,""),
        ("Business Networking Meet","Business","Meet professionals.","2027-09-05","10:00","The Orchid Hotel","Pune",399,120,""),
        ("Ganesh Festival Special","Cultural","Cultural celebrations.","2027-09-15","17:00","Dagdusheth Area","Pune",99,500,""),
        ("Cybersecurity Workshop","Technology","Learn online safety.","2027-09-25","10:00","MIT Campus","Pune",249,100,""),
        ("Fashion & Lifestyle Expo","Exhibition","Fashion and lifestyle brands.","2027-10-05","11:00","Pune Exhibition Centre","Pune",199,400,""),
        ("Diwali Shopping Festival","Festival","Festive shopping and entertainment.","2027-10-15","16:00","Amanora Mall","Pune",99,600,""),
        ("Startup Pitch Competition","Business","Startup ideas and pitches.","2027-11-05","10:00","Venture Center","Pune",299,150,""),
        ("Classical Music Evening","Music","Indian classical music.","2027-11-15","18:00","Balgandharva Rangmandir","Pune",449,250,""),
        ("Science & Innovation Fair","Education","Science projects and inventions.","2027-12-05","10:00","IUCAA","Pune",99,300,""),
        ("New Year Celebration 2028","Festival","New year celebration.","2027-12-25","19:00","Mahalaxmi Lawns","Pune",999,500,"")
    ]

    for event in samples:
        exists = c.execute(
            "SELECT id FROM events WHERE title=?", (event[0],)
        ).fetchone()

        if not exists:
            c.execute(
                """INSERT INTO events
                (title,category,description,event_date,event_time,
                 venue,city,price,seats,image)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                event
            )

    c.commit()
    c.close()


def login_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not session.get("uid"):
            flash("Please log in first.", "error"); return redirect(url_for("login"))
        return fn(*a, **kw)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if session.get("role") != "admin":
            abort(403)
        return fn(*a, **kw)
    return wrapper

@app.context_processor
def common():
    return {"current_user": session.get("name"), "is_admin": session.get("role") == "admin"}

@app.route("/")
def home():
    c=db()
    q=request.args.get("q","").strip()
    cat=request.args.get("category","")
    sql="SELECT * FROM events WHERE event_date >= date('now')"
    args=[]
    if q:
        sql += " AND (title LIKE ? OR city LIKE ? OR venue LIKE ?)"
        args += [f"%{q}%"]*3
    if cat:
        sql += " AND category=?"; args.append(cat)
    sql += " ORDER BY event_date,event_time"
    events=c.execute(sql,args).fetchall()
    categories=[r["category"] for r in c.execute("SELECT DISTINCT category FROM events ORDER BY category")]
    c.close()
    return render_template("home.html",events=events,categories=categories,q=q,category=cat)

@app.route("/register",methods=["GET","POST"])
def register():
    if request.method=="POST":
        name=request.form.get("name","").strip(); email=request.form.get("email","").strip().lower()
        pw=request.form.get("password","")
        if not name or len(pw)<6:
            flash("Enter your name and a password with at least 6 characters.","error")
        else:
            c=db()
            try:
                c.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",(name,email,generate_password_hash(pw)))
                c.commit(); flash("Account created. Please log in.","success"); return redirect(url_for("login"))
            except sqlite3.IntegrityError: flash("This email is already registered.","error")
            finally: c.close()
    return render_template("auth.html",mode="register")

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        email=request.form.get("email","").strip().lower(); pw=request.form.get("password","")
        c=db(); u=c.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone(); c.close()
        if u and check_password_hash(u["password"],pw):
            session.update(uid=u["id"],name=u["name"],role=u["role"])
            return redirect(url_for("admin") if u["role"]=="admin" else url_for("home"))
        flash("Incorrect email or password.","error")
    return render_template("auth.html",mode="login")

@app.route("/logout")
def logout():
    session.clear(); flash("You have been logged out.","success"); return redirect(url_for("home"))

@app.route("/event/<int:event_id>")
def event_detail(event_id):
    c=db(); event=c.execute("SELECT * FROM events WHERE id=?",(event_id,)).fetchone(); c.close()
    if not event: abort(404)
    return render_template("event.html",event=event)

@app.route("/book/<int:event_id>",methods=["POST"])
@login_required
def book(event_id):
    try: qty=int(request.form.get("qty","1"))
    except ValueError: qty=0
    c=db(); event=c.execute("SELECT * FROM events WHERE id=?",(event_id,)).fetchone()
    if not event: c.close(); abort(404)
    if qty<1 or qty>10: flash("Choose between 1 and 10 tickets.","error"); c.close(); return redirect(url_for("event_detail",event_id=event_id))
    if event["seats"]<qty: flash("Not enough seats available.","error"); c.close(); return redirect(url_for("event_detail",event_id=event_id))
    ref="EE-"+secrets.token_hex(4).upper()
    total=event["price"]*qty
    c.execute("INSERT INTO bookings(user_id,event_id,qty,total,ref) VALUES(?,?,?,?,?)",(session["uid"],event_id,qty,total,ref))
    c.execute("UPDATE events SET seats=seats-? WHERE id=?",(qty,event_id))
    c.commit(); bid=c.execute("SELECT last_insert_rowid()").fetchone()[0]; c.close()
    # Demo payment flow: no real money is charged.
    return redirect(url_for("payment",booking_id=bid))

@app.route("/payment/<int:booking_id>",methods=["GET","POST"])
@login_required
def payment(booking_id):
    c=db(); b=c.execute("SELECT b.*,e.title FROM bookings b JOIN events e ON e.id=b.event_id WHERE b.id=? AND b.user_id=?",(booking_id,session["uid"])).fetchone(); c.close()
    if not b: abort(404)
    if request.method=="POST":
        flash("Demo payment successful. No real payment was processed.","success")
        return redirect(url_for("ticket",booking_id=booking_id))
    return render_template("payment.html",booking=b)

@app.route("/my-bookings")
@login_required
def my_bookings():
    c=db(); rows=c.execute("SELECT b.*,e.title,e.event_date,e.event_time,e.venue,e.city FROM bookings b JOIN events e ON e.id=b.event_id WHERE b.user_id=? ORDER BY b.created_at DESC",(session["uid"],)).fetchall(); c.close()
    return render_template("bookings.html",rows=rows)

@app.route("/ticket/<int:booking_id>")
@login_required
def ticket(booking_id):
    c=db(); b=c.execute("SELECT b.*,u.name,u.email,e.title,e.event_date,e.event_time,e.venue,e.city FROM bookings b JOIN users u ON u.id=b.user_id JOIN events e ON e.id=b.event_id WHERE b.id=? AND b.user_id=?",(booking_id,session["uid"])).fetchone(); c.close()
    if not b: abort(404)
    return render_template("ticket.html",b=b)

@app.route("/ticket/<int:booking_id>/qr")
@login_required
def ticket_qr(booking_id):
    c=db(); b=c.execute("SELECT ref FROM bookings WHERE id=? AND user_id=?",(booking_id,session["uid"])).fetchone(); c.close()
    if not b: abort(404)
    img=qrcode.make("EventEase ticket reference: "+b["ref"])
    bio=BytesIO(); img.save(bio,format="PNG"); bio.seek(0)
    return send_file(bio,mimetype="image/png",download_name=f"{b['ref']}.png")

@app.route("/admin")
@login_required
@admin_required
def admin():
    c=db()
    stats={"events":c.execute("SELECT COUNT(*) FROM events").fetchone()[0],"users":c.execute("SELECT COUNT(*) FROM users WHERE role='user'").fetchone()[0],"bookings":c.execute("SELECT COUNT(*) FROM bookings").fetchone()[0],"revenue":c.execute("SELECT COALESCE(SUM(total),0) FROM bookings").fetchone()[0]}
    events=c.execute("SELECT * FROM events ORDER BY event_date DESC").fetchall()
    bookings=c.execute("SELECT b.*,u.name,e.title FROM bookings b JOIN users u ON u.id=b.user_id JOIN events e ON e.id=b.event_id ORDER BY b.created_at DESC LIMIT 30").fetchall()
    users=c.execute("SELECT id,name,email,created_at FROM users WHERE role='user' ORDER BY created_at DESC").fetchall()
    c.close()
    return render_template("admin.html",stats=stats,events=events,bookings=bookings,users=users)

@app.route("/admin/events/add",methods=["GET","POST"])
@login_required
@admin_required
def add_event():
    if request.method=="POST":
        data=[request.form.get(k,"").strip() for k in ["title","category","description","event_date","event_time","venue","city"]]
        try: price=float(request.form.get("price","0")); seats=int(request.form.get("seats","0"))
        except ValueError: price=-1; seats=-1
        if not all(data) or price<0 or seats<0:
            flash("Please complete all fields with valid price and seats.","error")
        else:
            c=db(); c.execute("INSERT INTO events(title,category,description,event_date,event_time,venue,city,price,seats,image) VALUES(?,?,?,?,?,?,?,?,?,?)",(*data,price,seats,request.form.get("image","").strip())); c.commit(); c.close()
            flash("Event added successfully.","success"); return redirect(url_for("admin"))
    return render_template("event_form.html",event=None)

@app.route("/admin/events/<int:event_id>/edit",methods=["GET","POST"])
@login_required
@admin_required
def edit_event(event_id):
    c=db(); event=c.execute("SELECT * FROM events WHERE id=?",(event_id,)).fetchone()
    if not event: c.close(); abort(404)
    if request.method=="POST":
        keys=["title","category","description","event_date","event_time","venue","city"]
        data=[request.form.get(k,"").strip() for k in keys]
        try: price=float(request.form.get("price","0")); seats=int(request.form.get("seats","0"))
        except ValueError: price=-1; seats=-1
        if not all(data) or price<0 or seats<0: flash("Please enter valid details.","error")
        else:
            c.execute("UPDATE events SET title=?,category=?,description=?,event_date=?,event_time=?,venue=?,city=?,price=?,seats=?,image=? WHERE id=?",(*data,price,seats,request.form.get("image","").strip(),event_id)); c.commit(); c.close()
            flash("Event updated.","success"); return redirect(url_for("admin"))
    c.close()
    return render_template("event_form.html",event=event)

@app.route("/admin/events/<int:event_id>/delete",methods=["POST"])
@login_required
@admin_required
def delete_event(event_id):
    c=db()
    if c.execute("SELECT COUNT(*) FROM bookings WHERE event_id=?",(event_id,)).fetchone()[0]:
        flash("Cannot delete an event that already has bookings.","error")
    else:
        c.execute("DELETE FROM events WHERE id=?",(event_id,)); c.commit(); flash("Event deleted.","success")
    c.close(); return redirect(url_for("admin"))

@app.errorhandler(403)
def forbidden(e): return render_template("message.html",title="Access denied",message="Admin access is required."),403
@app.errorhandler(404)
def not_found(e): return render_template("message.html",title="Not found",message="The page or event could not be found."),404

if __name__=="__main__":
    init_db()
    app.run(debug=True)
