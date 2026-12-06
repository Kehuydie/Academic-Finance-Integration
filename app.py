
import os, sqlite3, secrets, uuid
from pathlib import Path
from datetime import datetime
from functools import wraps
from flask import Flask, request, jsonify, session, render_template
from werkzeug.security import generate_password_hash, check_password_hash
from lxml import etree

ROOT=Path(__file__).resolve().parent
DB=ROOT/"academic_finance.db"
app=Flask(__name__)
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "academic-finance-integration-dev-secret-key-2026"
)
app.config.update(SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE="Lax",MAX_CONTENT_LENGTH=5*1024*1024)
PARSER=etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False)
ANS="http://ptit.edu.vn/academic"; FNS="http://ptit.edu.vn/finance"

def connect():
    c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON");return c
def stamp(): return datetime.now().astimezone().isoformat(timespec="seconds")
def init_db():
    c=connect()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,username TEXT UNIQUE,password TEXT,name TEXT,email TEXT,role TEXT,active INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY,user_id INTEGER UNIQUE,code TEXT UNIQUE,major TEXT);
    CREATE TABLE IF NOT EXISTS teachers(id INTEGER PRIMARY KEY,user_id INTEGER UNIQUE,code TEXT UNIQUE,department TEXT);
    CREATE TABLE IF NOT EXISTS courses(id INTEGER PRIMARY KEY,code TEXT UNIQUE,name TEXT,credits INTEGER,price INTEGER,open INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS registrations(id INTEGER PRIMARY KEY,code TEXT UNIQUE,student_id INTEGER,course_id INTEGER,semester TEXT,status TEXT,created TEXT,UNIQUE(student_id,course_id,semester));
    CREATE TABLE IF NOT EXISTS invoices(id INTEGER PRIMARY KEY,invoice_id TEXT UNIQUE,student_id INTEGER,semester TEXT,total REAL,status TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,user_id INTEGER,action TEXT,file TEXT,status TEXT,message TEXT,time TEXT);
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        payment_code TEXT UNIQUE NOT NULL,
        invoice_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        method TEXT NOT NULL,
        transaction_code TEXT UNIQUE NOT NULL,
        status TEXT NOT NULL DEFAULT 'SUCCESS',
        paid_at TEXT NOT NULL,
        created TEXT NOT NULL,
        FOREIGN KEY(invoice_id) REFERENCES invoices(id)
    );

    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        type TEXT DEFAULT 'INFO',
        is_read INTEGER DEFAULT 0,
        created_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    );
    """)
    invoice_columns = [
        row["name"]
        for row in c.execute("PRAGMA table_info(invoices)").fetchall()
    ]

    if "due_date" not in invoice_columns:
        c.execute(
            "ALTER TABLE invoices ADD COLUMN due_date TEXT"
        )

    if "updated_at" not in invoice_columns:
        c.execute(
            "ALTER TABLE invoices ADD COLUMN updated_at TEXT"
        )
     # Kiểm tra và bổ sung cột created cho payments
    payment_columns = [
        row["name"]
        for row in c.execute("PRAGMA table_info(payments)").fetchall()
    ]

    if "created" not in payment_columns:
        c.execute(
            "ALTER TABLE payments ADD COLUMN created TEXT"
        )
    if not c.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
        def add(un,pw,n,email,role,code=None):
            cur=c.execute("INSERT INTO users(username,password,name,email,role) VALUES(?,?,?,?,?)",(un,generate_password_hash(pw),n,email,role))
            if role=="student":c.execute("INSERT INTO students(user_id,code,major) VALUES(?,?,?)",(cur.lastrowid,code,"CNTT"))
            if role=="teacher":c.execute("INSERT INTO teachers(user_id,code,department) VALUES(?,?,?)",(cur.lastrowid,code,"CNTT"))
        add("admin","admin123","Quản trị viên","admin@ptit.edu.vn","admin")
        add("teacher1","teacher123","Nguyễn Văn Giảng","teacher@ptit.edu.vn","teacher","GV001")
        add("student1","student123","Trần Minh Sinh","student1@ptit.edu.vn","student","B24DCCN001")
        add("student2","student123","Lê Thu Hà","student2@ptit.edu.vn","student","B24DCCN002")
        c.executemany("INSERT INTO courses(code,name,credits,price) VALUES(?,?,?,?)",[
        ("INT1306","Tích hợp hệ thống",3,450000),("INT1310","Lập trình Web",3,450000),("CSE202","Cấu trúc dữ liệu",4,450000),("MAT101","Toán rời rạc",3,400000),("DBI202","Cơ sở dữ liệu",3,450000)])
    c.commit();c.close()
def current():
    if not session.get("uid"):return None
    c=connect();r=c.execute("""
    SELECT
        id,
        username,
        name,
        name AS full_name,
        email,
        role,
        active
    FROM users
    WHERE id = ?
    """,(session["uid"],)).fetchone();c.close()
    if not r:return None
    d=dict(r);d["full_name"]=d["name"];return d
def login_required(fn):
    @wraps(fn)
    def w(*a,**k):
        u=current()
        if not u or not u["active"]:session.clear();return jsonify(error="Vui lòng đăng nhập"),401
        return fn(*a,**k)
    return w
def roles(*rs):
    def dec(fn):
        @wraps(fn)
        @login_required
        def w(*a,**k):
            if current()["role"] not in rs:return jsonify(error="Bạn không có quyền truy cập"),403
            return fn(*a,**k)
        return w
    return dec
def audit(action,file="",status="SUCCESS",message=""):
    c=connect();c.execute("INSERT INTO history(user_id,action,file,status,message,time) VALUES(?,?,?,?,?,?)",(session.get("uid"),action,file,status,message,stamp()));c.commit();c.close()

def create_notification(user_id, title, message, kind="INFO"):
    c = connect()
    c.execute("""
        INSERT INTO notifications
        (user_id, title, message, type, is_read, created_at)
        VALUES (?, ?, ?, ?, 0, ?)
    """, (user_id, title, message, kind, stamp()))
    c.commit()
    c.close()


def get_invoice_payment_status(invoice_id, conn=None):
    own_conn = conn is None
    c = conn or connect()

    invoice = c.execute(
        "SELECT * FROM invoices WHERE id = ?",
        (invoice_id,)
    ).fetchone()

    if not invoice:
        if own_conn:
            c.close()
        return None

    paid = c.execute("""
        SELECT COALESCE(SUM(amount), 0)
        FROM payments
        WHERE invoice_id = ? AND status = 'SUCCESS'
    """, (invoice_id,)).fetchone()[0]

    total = float(invoice["total"])
    remaining = max(total - paid, 0)

    if paid >= total:
        status = "PAID"
    elif paid > 0:
        status = "PARTIAL"
    else:
        status = "UNPAID"

    if own_conn:
        c.close()

    return {
        "total": total,
        "paid": float(paid),
        "remaining": remaining,
        "status": status
    }

def parse(data):return etree.fromstring(data,parser=PARSER)
def validate(data,kind):
    try:
        doc=parse(data);schema=etree.XMLSchema(etree.parse(str(ROOT/"schemas"/(kind+".xsd")),PARSER));schema.assertValid(doc);return True,"XML hợp lệ theo "+kind+".xsd"
    except Exception as e:return False,str(e)
def upload():
    f=request.files.get("file")
    if not f or not f.filename:raise ValueError("Chưa chọn file XML")
    if not f.filename.lower().endswith(".xml"):raise ValueError("Chỉ nhận file XML")
    b=f.read()
    if not b:raise ValueError("File rỗng")
    return Path(f.filename).name,b
def student_id(uid):
    c=connect();r=c.execute("SELECT id FROM students WHERE user_id=?",(uid,)).fetchone();c.close();return r["id"] if r else None
@app.get("/")
def home():return render_template("index.html")
@app.post("/api/login")
def do_login():
    d=request.get_json();c=connect();u=c.execute("SELECT * FROM users WHERE username=?",(d.get("username",""),)).fetchone();c.close()
    if not u or not check_password_hash(u["password"],d.get("password","")) or not u["active"]:return jsonify(error="Sai tài khoản/mật khẩu hoặc tài khoản bị khóa"),401
    session.clear();session["uid"]=u["id"];audit("LOGIN");return jsonify(user=current())
@app.post("/api/logout")
@login_required
def logout():audit("LOGOUT");session.clear();return jsonify(ok=True)
@app.get("/api/me")
@login_required
def me():return jsonify(current())
@app.post("/api/password")
@login_required
def password():
    d=request.get_json();c=connect();u=c.execute("SELECT password FROM users WHERE id=?",(session["uid"],)).fetchone()
    if not check_password_hash(u["password"],d.get("old","")):c.close();return jsonify(error="Mật khẩu cũ không đúng"),400
    if len(d.get("new",""))<8:c.close();return jsonify(error="Mật khẩu mới cần ít nhất 8 ký tự"),400
    c.execute("UPDATE users SET password=? WHERE id=?",(generate_password_hash(d["new"]),session["uid"]));c.commit();c.close();return jsonify(ok=True)
@app.get("/api/dashboard")
@login_required
def dashboard():
    c=connect();d={"users":c.execute("SELECT COUNT(*) FROM users").fetchone()[0] if current()["role"]=="admin" else "—","students":c.execute("SELECT COUNT(*) FROM students").fetchone()[0],"courses":c.execute("SELECT COUNT(*) FROM courses").fetchone()[0],"xml":c.execute("SELECT COUNT(*) FROM history WHERE action IN ('VALIDATE','TRANSFORM')").fetchone()[0],"pass":c.execute("SELECT COUNT(*) FROM history WHERE status='SUCCESS' AND action IN ('VALIDATE','TRANSFORM')").fetchone()[0],"fail":c.execute("SELECT COUNT(*) FROM history WHERE status='FAILED'").fetchone()[0]};c.close();return jsonify(d)
# =========================================
# FINANCE DASHBOARD API - ADMIN
# =========================================

@app.get("/api/dashboard/finance")
@roles("admin")
def finance_dashboard():
    c = connect()

    try:
        # 1. Lấy danh sách hóa đơn và số tiền đã thanh toán
        invoices = c.execute("""
            SELECT
                i.id,
                i.invoice_id,
                i.semester,
                i.total,
                s.code AS student_code,
                u.name AS student_name,
                COALESCE(SUM(
                    CASE
                        WHEN p.status = 'SUCCESS' THEN p.amount
                        ELSE 0
                    END
                ), 0) AS paid
            FROM invoices i
            JOIN students s ON s.id = i.student_id
            JOIN users u ON u.id = s.user_id
            LEFT JOIN payments p ON p.invoice_id = i.id
            GROUP BY
                i.id,
                i.invoice_id,
                i.semester,
                i.total,
                s.code,
                u.name
            ORDER BY i.id DESC
        """).fetchall()

        # 2. Tính tổng quan tài chính
        total_invoice = 0
        total_paid = 0
        total_remaining = 0

        paid_count = 0
        partial_count = 0
        unpaid_count = 0

        semester_data = {}

        for invoice in invoices:
            total = float(invoice["total"] or 0)
            paid = float(invoice["paid"] or 0)
            remaining = max(total - paid, 0)

            total_invoice += total
            total_paid += paid
            total_remaining += remaining

            if paid >= total:
                status = "PAID"
                paid_count += 1
            elif paid > 0:
                status = "PARTIAL"
                partial_count += 1
            else:
                status = "UNPAID"
                unpaid_count += 1

            semester = invoice["semester"] or "Chưa xác định"

            if semester not in semester_data:
                semester_data[semester] = {
                    "semester": semester,
                    "total": 0,
                    "paid": 0,
                    "remaining": 0
                }

            semester_data[semester]["total"] += total
            semester_data[semester]["paid"] += paid
            semester_data[semester]["remaining"] += remaining

        # 3. Tỷ lệ thu học phí
        collection_rate = (
            round(total_paid / total_invoice * 100, 2)
            if total_invoice > 0 else 0
        )

        # 4. Lấy 10 giao dịch gần đây
        recent_payments = c.execute("""
            SELECT
                p.payment_code,
                p.transaction_code,
                p.amount,
                p.method,
                p.status,
                p.paid_at,
                i.invoice_id,
                i.semester,
                s.code AS student_code,
                u.name AS student_name
            FROM payments p
            JOIN invoices i ON i.id = p.invoice_id
            JOIN students s ON s.id = i.student_id
            JOIN users u ON u.id = s.user_id
            ORDER BY p.id DESC
            LIMIT 10
        """).fetchall()

        return jsonify({
            "summary": {
                "total_invoice": total_invoice,
                "total_paid": total_paid,
                "total_remaining": total_remaining,
                "collection_rate": collection_rate,
                "invoice_count": len(invoices),
                "paid_count": paid_count,
                "partial_count": partial_count,
                "unpaid_count": unpaid_count
            },
            "by_semester": list(semester_data.values()),
            "recent_payments": [
                dict(row) for row in recent_payments
            ]
        })

    except Exception as e:
        return jsonify(error=str(e)), 500

    finally:
        c.close()
@app.get("/api/users")
@roles("admin")
def users():
    c=connect();a=[dict(x) for x in c.execute("SELECT id,username,name,email,role,active FROM users ORDER BY id DESC")];c.close();return jsonify(items=a)
@app.post("/api/users")
@roles("admin")
def create_user():
    d=request.get_json()
    if d.get("role") not in ("admin","teacher","student") or len(d.get("password",""))<8:return jsonify(error="Dữ liệu không hợp lệ; mật khẩu tối thiểu 8 ký tự"),400
    c=connect()
    try:
        cur=c.execute("INSERT INTO users(username,password,name,email,role) VALUES(?,?,?,?,?)",(d["username"],generate_password_hash(d["password"]),d["name"],d.get("email",""),d["role"]))
        if d["role"]=="student":c.execute("INSERT INTO students(user_id,code,major) VALUES(?,?,?)",(cur.lastrowid,"SV"+str(cur.lastrowid).zfill(5),"CNTT"))
        if d["role"]=="teacher":c.execute("INSERT INTO teachers(user_id,code,department) VALUES(?,?,?)",(cur.lastrowid,"GV"+str(cur.lastrowid).zfill(4),"CNTT"))
        c.commit()
    except sqlite3.IntegrityError:c.close();return jsonify(error="Username đã tồn tại"),400
    c.close();return jsonify(ok=True),201
@app.post("/api/users/<int:uid>/toggle")
@roles("admin")
def toggle(uid):
    if uid==session["uid"]:return jsonify(error="Không thể khóa tài khoản của chính mình"),400
    c=connect();u=c.execute("SELECT active FROM users WHERE id=?",(uid,)).fetchone()
    if not u:c.close();return jsonify(error="Không tìm thấy user"),404
    c.execute("UPDATE users SET active=? WHERE id=?",(0 if u["active"] else 1,uid));c.commit();c.close();return jsonify(ok=True)
@app.get("/api/students")
@roles("admin","teacher")
def student_list():
    c=connect();a=[dict(x) for x in c.execute("SELECT s.code,u.name,s.major,u.email FROM students s JOIN users u ON u.id=s.user_id")];c.close();return jsonify(items=a)
@app.get("/api/courses")
@login_required
def courses():
    c=connect();a=[dict(x) for x in c.execute("SELECT * FROM courses ORDER BY code")];c.close();return jsonify(items=a)
@app.post("/api/register")
@roles("student")
def register():
    d=request.get_json();sid=student_id(session["uid"]);c=connect();course=c.execute("SELECT * FROM courses WHERE id=?",(d.get("course_id"),)).fetchone()
    if not course or not course["open"]:c.close();return jsonify(error="Học phần không mở hoặc không tồn tại"),400
    exists=c.execute("SELECT 1 FROM registrations WHERE student_id=? AND course_id=? AND semester='20261'",(sid,course["id"])).fetchone()
    credits=c.execute("SELECT COALESCE(SUM(c.credits),0) FROM registrations r JOIN courses c ON c.id=r.course_id WHERE r.student_id=? AND r.semester='20261' AND r.status!='REJECTED'",(sid,)).fetchone()[0]
    if exists:c.close();return jsonify(error="Đã đăng ký học phần này"),400
    if credits+course["credits"]>24:c.close();return jsonify(error="Vượt giới hạn 24 tín chỉ"),400
    code="REG"+datetime.now().strftime("%Y%m%d%H%M%S")+str(secrets.randbelow(90)+10)
    try:c.execute("INSERT INTO registrations(code,student_id,course_id,semester,status,created) VALUES(?,?,?,?,?,?)",(code,sid,course["id"],"20261","PENDING",stamp()));c.commit()
    except sqlite3.IntegrityError:c.close();return jsonify(error="Đăng ký trùng"),400
    c.close();audit("REGISTER",message=code);return jsonify(ok=True),201
def reg_query(where="",args=()):
    c=connect();rows=c.execute("""SELECT r.id,r.code,r.status,s.code student_code,u.name student,c.code course,c.name course_name,c.credits,c.price,c.credits*c.price amount
    FROM registrations r JOIN students s ON s.id=r.student_id JOIN users u ON u.id=s.user_id JOIN courses c ON c.id=r.course_id """+where+" ORDER BY r.id DESC",args).fetchall();c.close()
    return [dict(x) for x in rows]
@app.get("/api/registrations")
@roles("admin","teacher")
def all_regs():return jsonify(items=reg_query())
@app.get("/api/registrations/mine")
@roles("student")
def mine_regs():return jsonify(items=reg_query("WHERE r.student_id=?",(student_id(session["uid"]),)))
@app.post("/api/registrations/<int:rid>/approve")
@roles("admin","teacher")
def approve(rid):
    c=connect();r=c.execute("SELECT * FROM registrations WHERE id=?",(rid,)).fetchone()
    if not r:c.close();return jsonify(error="Không tìm thấy đăng ký"),404
    c.execute("UPDATE registrations SET status='APPROVED' WHERE id=?",(rid,))
    total=c.execute("SELECT SUM(c.credits*c.price) FROM registrations r JOIN courses c ON c.id=r.course_id WHERE r.student_id=? AND r.semester=? AND r.status='APPROVED'",(r["student_id"],r["semester"])).fetchone()[0] or 0
    student=c.execute("SELECT code FROM students WHERE id=?",(r["student_id"],)).fetchone()
    inv=f"INV-{student['code']}-{r['semester']}"
    c.execute("INSERT INTO invoices(invoice_id,student_id,semester,total,status,created) VALUES(?,?,?,?,?,?) ON CONFLICT(invoice_id) DO UPDATE SET total=excluded.total",(inv,r["student_id"],r["semester"],total,"UNPAID",stamp()))
    c.commit()
    c.close()

    user = connect()
    student_user = user.execute("""
        SELECT user_id FROM students WHERE id = ?
    """, (r["student_id"],)).fetchone()
    user.close()

    if student_user:
        create_notification(
            student_user["user_id"],
            "Hóa đơn học phí mới",
            f"Hóa đơn {inv} đã được tạo. "
            f"Tổng học phí: {total:,.0f} VND.",
            "INVOICE"
        )

    audit("APPROVE_REGISTRATION", message=r["code"])
    return jsonify(ok=True)

@app.get("/api/invoices")
@roles("admin","teacher")
def invoices_all():return invoice_result(None)
@app.get("/api/invoices/mine")
@roles("student")
def invoices_mine():return invoice_result(student_id(session["uid"]))
def invoice_result(sid):
    c=connect();q="SELECT i.*,s.code student_code,u.name FROM invoices i JOIN students s ON s.id=i.student_id JOIN users u ON u.id=s.user_id";args=()
    if sid is not None:q+=" WHERE i.student_id=?";args=(sid,)
    a=[dict(x) for x in c.execute(q+" ORDER BY i.id DESC",args)];c.close();return jsonify(items=a)
# =========================
# PAYMENT API
# =========================

@app.post("/api/invoices/<int:invoice_id>/pay")
@roles("student")
def pay_invoice(invoice_id):
    data = request.get_json(silent=True) or {}

    method = data.get("method", "BANK_TRANSFER")
    allowed_methods = [
        "BANK_TRANSFER",
        "E_WALLET",
        "CASH"
    ]

    if method not in allowed_methods:
        return jsonify(error="Phương thức thanh toán không hợp lệ"), 400

    try:
        amount = float(data.get("amount", 0))
    except (TypeError, ValueError):
        return jsonify(error="Số tiền thanh toán không hợp lệ"), 400

    if amount <= 0:
        return jsonify(error="Số tiền phải lớn hơn 0"), 400

    sid = student_id(session["uid"])

    if not sid:
        return jsonify(error="Không tìm thấy hồ sơ sinh viên"), 404

    c = connect()

    try:
        # Khóa ghi để tránh hai giao dịch cùng thanh toán một số dư
        c.execute("BEGIN IMMEDIATE")

        invoice = c.execute("""
            SELECT *
            FROM invoices
            WHERE id = ? AND student_id = ?
        """, (invoice_id, sid)).fetchone()

        if not invoice:
            c.rollback()
            return jsonify(error="Không tìm thấy hóa đơn"), 404

        total = float(invoice["total"] or 0)

        paid = c.execute("""
            SELECT COALESCE(SUM(amount), 0)
            FROM payments
            WHERE invoice_id = ? AND status = 'SUCCESS'
        """, (invoice_id,)).fetchone()[0]

        remaining = max(total - float(paid), 0)

        if remaining <= 0:
            c.rollback()
            return jsonify(error="Hóa đơn đã được thanh toán đầy đủ"), 400

        if amount > remaining:
            c.rollback()
            return jsonify(
                error=f"Số tiền thanh toán vượt quá công nợ. Còn phải đóng {remaining:,.0f} VNĐ"
            ), 400

        payment_code = "PAY-" + uuid.uuid4().hex[:10].upper()
        transaction_code = "TXN-" + uuid.uuid4().hex[:12].upper()
        paid_at = stamp()

        c.execute("""
            INSERT INTO payments (
                payment_code,
                invoice_id,
                amount,
                method,
                transaction_code,
                status,
                paid_at,
                created
            )
            VALUES (?, ?, ?, ?, ?, 'SUCCESS', ?, ?)
        """, (
            payment_code,
            invoice_id,
            amount,
            method,
            transaction_code,
            paid_at,
            paid_at
        ))

        new_paid = float(paid) + amount
        new_remaining = max(total - new_paid, 0)

        if new_remaining <= 0:
            invoice_status = "PAID"
        else:
            invoice_status = "PARTIAL"

        c.execute("""
            UPDATE invoices
            SET status = ?
            WHERE id = ?
        """, (invoice_status, invoice_id))

        c.commit()

        create_notification(
            session["uid"],
            "Thanh toán thành công",
            f"Hóa đơn {invoice['invoice_id']} đã thanh toán "
            f"{amount:,.0f} VND. Mã giao dịch: {transaction_code}",
            "PAYMENT"
        )

        audit(
            "PAYMENT",
            status="SUCCESS",
            message=f"{payment_code} - {amount:,.0f} VND"
        )

        return jsonify({
            "ok": True,
            "message": "Thanh toán thành công",
            "payment": {
                "payment_code": payment_code,
                "transaction_code": transaction_code,
                "amount": amount,
                "method": method,
                "paid_at": paid_at
            },
            "invoice": {
                "total": total,
                "paid": new_paid,
                "remaining": new_remaining,
                "status": invoice_status
            }
        }), 201

    except Exception as e:
        c.rollback()
        return jsonify(error=str(e)), 500

    finally:
        c.close()
# =========================
# PAYMENT HISTORY API
# =========================

@app.get("/api/invoices/mine/payments")
@roles("student")
def my_payment_history():
    sid = student_id(session["uid"])

    c = connect()

    rows = c.execute("""
        SELECT
            p.payment_code,
            p.transaction_code,
            p.amount,
            p.method,
            p.status,
            p.paid_at,
            i.invoice_id,
            i.semester
        FROM payments p
        JOIN invoices i ON i.id = p.invoice_id
        WHERE i.student_id = ?
        ORDER BY p.id DESC
    """, (sid,)).fetchall()

    c.close()

    return jsonify(items=[dict(row) for row in rows])
def sample_xml():
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
    '<a:AcademicRegistration xmlns:a="http://ptit.edu.vn/academic" registrationId="REG202612040001" createdAt="'+stamp()+'">'
    '<a:Student><a:StudentId>B24DCCN001</a:StudentId><a:FullName>Tran Minh Sinh</a:FullName><a:Email>student1@ptit.edu.vn</a:Email><a:Major>CNTT</a:Major></a:Student>'
    '<a:Semester><a:SemesterId>20261</a:SemesterId><a:SemesterName>Hoc ky 1 2026-2027</a:SemesterName></a:Semester>'
    '<a:Courses><a:Course><a:CourseId>INT1306</a:CourseId><a:CourseName>Tich hop he thong</a:CourseName><a:Credits>3</a:Credits><a:TuitionPerCredit>450000</a:TuitionPerCredit></a:Course>'
    '<a:Course><a:CourseId>INT1310</a:CourseId><a:CourseName>Lap trinh Web</a:CourseName><a:Credits>3</a:Credits><a:TuitionPerCredit>450000</a:TuitionPerCredit></a:Course></a:Courses></a:AcademicRegistration>')
@app.post("/api/xml/generate")
@roles("admin","teacher","student")
def generate():
    xml=sample_xml()
    if current()["role"]=="student":
        sid=student_id(session["uid"]);c=connect();rows=c.execute("""
    SELECT c.*
    FROM registrations r
    JOIN courses c ON c.id = r.course_id
    WHERE r.student_id = ?
      AND r.semester = ?
      AND r.status = 'APPROVED'
    ORDER BY r.id
""",(sid,"20261")).fetchall();u=c.execute("SELECT s.code,u.name,u.email,s.major FROM students s JOIN users u ON u.id=s.user_id WHERE s.id=?",(sid,)).fetchone();c.close()
        if not rows:return jsonify(error="Bạn chưa đăng ký học phần"),400
        root=etree.Element("{%s}AcademicRegistration"%ANS,nsmap={"a":ANS});root.set("registrationId","REG"+datetime.now().strftime("%Y%m%d%H%M%S"));root.set("createdAt",stamp())
        st=etree.SubElement(root,"{%s}Student"%ANS)
        for k,v in [("StudentId",u["code"]),("FullName",u["name"]),("Email",u["email"]),("Major",u["major"])]:etree.SubElement(st,"{%s}%s"%(ANS,k)).text=v
        sem=etree.SubElement(root,"{%s}Semester"%ANS);etree.SubElement(sem,"{%s}SemesterId"%ANS).text="20261";etree.SubElement(sem,"{%s}SemesterName"%ANS).text="Hoc ky 1 2026-2027"
        cs=etree.SubElement(root,"{%s}Courses"%ANS)
        for r in rows:
            el=etree.SubElement(cs,"{%s}Course"%ANS)
            for k,v in [("CourseId",r["code"]),("CourseName",r["name"]),("Credits",r["credits"]),("TuitionPerCredit",r["price"])]:etree.SubElement(el,"{%s}%s"%(ANS,k)).text=str(v)
        xml=etree.tostring(root,pretty_print=True,xml_declaration=True,encoding="UTF-8").decode()
    audit("GENERATE_XML");return jsonify(xml=xml)
@app.post("/api/xml/validate")
@roles("admin","teacher")
def xml_validate():
    try:
        name,data=upload();kind=request.form.get("schema","academic")
        if kind not in ("academic","finance"):return jsonify(error="Schema không hợp lệ"),400
        ok,msg=validate(data,kind);audit("VALIDATE",name,"SUCCESS" if ok else "FAILED",msg[:300]);return jsonify(valid=ok,message=msg)
    except Exception as e:audit("VALIDATE",status="FAILED",message=str(e));return jsonify(error=str(e)),400
@app.post("/api/xml/transform")
@roles("admin","teacher")
def transform():
    name=""
    try:
        name,data=upload();ok,msg=validate(data,"academic")
        if not ok:raise ValueError("Academic XSD validation thất bại: "+msg)
        tr=etree.XSLT(etree.parse(str(ROOT/"xslt/academic_to_finance.xslt"),PARSER));res=tr(parse(data))
        out=etree.tostring(res,pretty_print=True,xml_declaration=True,encoding="UTF-8")
        ok,msg=validate(out,"finance")
        if not ok:raise ValueError("Finance XSD validation thất bại: "+msg)
        (ROOT/"data/output"/(uuid.uuid4().hex[:8]+"_finance.xml")).write_bytes(out)
        root=parse(out);total=float(root.xpath("string(f:TotalAmount)",namespaces={"f":FNS}) or 0)
        audit("TRANSFORM",name,"SUCCESS","Finance XSD PASS")
        return jsonify(xml=out.decode(),total=total)
    except Exception as e:audit("TRANSFORM",name,"FAILED",str(e)[:300]);return jsonify(error=str(e)),400
@app.post("/api/tests")
@roles("admin","teacher")
def tests():
    good=sample_xml().encode()
    bad1=good.replace(b"<a:Credits>3</a:Credits>",b"<a:Credits>0</a:Credits>",1)
    bad2=good.replace(b"<a:Email>student1@ptit.edu.vn</a:Email>",b"",1)
    bad3=good.replace(b"student1@ptit.edu.vn",b"bad-email")
    malformed=b"<broken>"
    cases=[("XML hợp lệ",good,True),("Credits bằng 0",bad1,False),("Thiếu Email",bad2,False),("Email sai",bad3,False),("Sai cú pháp XML",malformed,False)]
    items=[]
    for n,b,expected in cases:
        actual,msg=validate(b,"academic") if b else (False,"Empty")
        items.append({"name":n,"actual":"VALID" if actual else "INVALID","pass":actual==expected})
    audit("RUN_TESTS",status="SUCCESS",message=f"{sum(x['pass'] for x in items)}/{len(items)} passed")
    return jsonify(items=items,total=len(items),pass_count=sum(x["pass"] for x in items))
@app.get("/api/history")
@roles("admin","teacher")
def history():
    c=connect()
    if current()["role"]=="admin":rows=c.execute("SELECT h.*,u.username FROM history h LEFT JOIN users u ON u.id=h.user_id ORDER BY h.id DESC LIMIT 150").fetchall()
    else:rows=c.execute("SELECT h.*,u.username FROM history h LEFT JOIN users u ON u.id=h.user_id WHERE h.user_id=? ORDER BY h.id DESC LIMIT 150",(session["uid"],)).fetchall()
    c.close();return jsonify(items=[{"time":r["time"],"username":r["username"] or "","action":r["action"],"file":r["file"],"status":r["status"],"message":r["message"]} for r in rows])

@app.get("/api/invoices/<int:invoice_id>")
@login_required
def invoice_detail(invoice_id):
    c = connect()

    if current()["role"] == "student":
        sid = student_id(session["uid"])
        invoice = c.execute("""
            SELECT i.*, s.code student_code, u.name
            FROM invoices i
            JOIN students s ON s.id = i.student_id
            JOIN users u ON u.id = s.user_id
            WHERE i.id = ? AND i.student_id = ?
        """, (invoice_id, sid)).fetchone()
    else:
        if current()["role"] not in ("admin", "teacher"):
            c.close()
            return jsonify(error="Không có quyền"), 403

        invoice = c.execute("""
            SELECT i.*, s.code student_code, u.name
            FROM invoices i
            JOIN students s ON s.id = i.student_id
            JOIN users u ON u.id = s.user_id
            WHERE i.id = ?
        """, (invoice_id,)).fetchone()

    if not invoice:
        c.close()
        return jsonify(error="Không tìm thấy hóa đơn"), 404

    payments = [
        dict(x) for x in c.execute("""
            SELECT * FROM payments
            WHERE invoice_id = ?
            ORDER BY id DESC
        """, (invoice_id,)).fetchall()
    ]

    result = get_invoice_payment_status(invoice_id, c)
    c.close()

    return jsonify(
        invoice=dict(invoice),
        payment_summary=result,
        payments=payments
    )

@app.get("/api/notifications")
@login_required
def get_notifications():
    c = connect()

    rows = c.execute("""
        SELECT * FROM notifications
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 100
    """, (session["uid"],)).fetchall()

    unread = c.execute("""
        SELECT COUNT(*) FROM notifications
        WHERE user_id = ? AND is_read = 0
    """, (session["uid"],)).fetchone()[0]

    c.close()

    return jsonify(
        items=[dict(x) for x in rows],
        unread=unread
    )


@app.post("/api/notifications/<int:notification_id>/read")
@login_required
def mark_notification_read(notification_id):
    c = connect()

    cur = c.execute("""
        UPDATE notifications
        SET is_read = 1
        WHERE id = ? AND user_id = ?
    """, (notification_id, session["uid"]))

    c.commit()
    c.close()

    if cur.rowcount == 0:
        return jsonify(error="Không tìm thấy thông báo"), 404

    return jsonify(ok=True)


@app.post("/api/notifications/read-all")
@login_required
def mark_all_notifications_read():
    c = connect()

    c.execute("""
        UPDATE notifications
        SET is_read = 1
        WHERE user_id = ?
    """, (session["uid"],))

    c.commit()
    c.close()

    return jsonify(ok=True)

@app.errorhandler(413)
def too_big(e):return jsonify(error="File vượt giới hạn 5MB"),413
if __name__=="__main__":
    init_db()
    print("Academic – Finance Integration: http://127.0.0.1:5000")
    app.run(host="127.0.0.1",port=5000,debug=False)
