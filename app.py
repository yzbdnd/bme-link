import os
from datetime import datetime, timezone
from functools import wraps

from flask import Flask, jsonify, request, session, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__, static_folder="static", static_url_path="")
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-before-deployment")
db_url = os.environ.get("DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "bme_link.db"))
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(40), nullable=True)
    role = db.Column(db.String(20), nullable=False)  # customer, engineer, hospital, admin
    password_hash = db.Column(db.String(255), nullable=False)
    specialty = db.Column(db.String(160), nullable=True)
    service_area = db.Column(db.String(160), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class ServiceRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    customer_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(40), nullable=False)
    city = db.Column(db.String(120), nullable=False)
    device = db.Column(db.String(160), nullable=False)
    issue = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(30), default="new", nullable=False)
    inspection_fee = db.Column(db.Float, nullable=True)
    labor_fee = db.Column(db.Float, nullable=True)
    parts_fee = db.Column(db.Float, nullable=True)
    assigned_engineer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class HospitalInquiry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    facility = db.Column(db.String(180), nullable=False)
    contact = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(40), nullable=False)
    city = db.Column(db.String(120), nullable=False)
    details = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(30), default="new", nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

def user_payload(user):
    return {"id": user.id, "name": user.name, "email": user.email, "phone": user.phone,
            "role": user.role, "specialty": user.specialty, "service_area": user.service_area}

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"error": "يلزم تسجيل الدخول"}), 401
        return fn(*args, **kwargs)
    return wrapper

def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            user = db.session.get(User, session["user_id"])
            if not user or user.role not in roles:
                return jsonify({"error": "ليس لديك صلاحية"}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator

@app.get("/")
def home():
    return send_from_directory(app.static_folder, "index.html")

@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "service": "BME LINK API"})

@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    name, email, password = (data.get("name") or "").strip(), (data.get("email") or "").strip().lower(), data.get("password") or ""
    role = data.get("role") or "customer"
    if not name or not email or len(password) < 8:
        return jsonify({"error": "أدخل الاسم والبريد وكلمة مرور من 8 أحرف على الأقل"}), 400
    if role not in ("customer", "engineer", "hospital"):
        return jsonify({"error": "نوع الحساب غير صالح"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "البريد مستخدم بالفعل"}), 409
    user = User(name=name, email=email, phone=data.get("phone"), role=role,
                password_hash=generate_password_hash(password),
                specialty=data.get("specialty"), service_area=data.get("service_area"))
    db.session.add(user)
    db.session.commit()
    session["user_id"] = user.id
    return jsonify({"user": user_payload(user)}), 201

@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    user = User.query.filter_by(email=email).first()
    if not user or not check_password_hash(user.password_hash, data.get("password") or ""):
        return jsonify({"error": "بيانات الدخول غير صحيحة"}), 401
    session["user_id"] = user.id
    return jsonify({"user": user_payload(user)})

@app.post("/api/logout")
@login_required
def logout():
    session.clear()
    return jsonify({"status": "logged_out"})

@app.get("/api/me")
@login_required
def me():
    user = db.session.get(User, session["user_id"])
    return jsonify({"user": user_payload(user)})

@app.post("/api/service-requests")
def create_service_request():
    data = request.get_json(silent=True) or {}
    required = ["customer_name", "phone", "city", "device"]
    if any(not str(data.get(k) or "").strip() for k in required):
        return jsonify({"error": "أكمل الاسم والهاتف والمدينة ونوع الجهاز"}), 400
    current_user = db.session.get(User, session["user_id"]) if session.get("user_id") else None
    item = ServiceRequest(customer_id=current_user.id if current_user else None,
        customer_name=data["customer_name"].strip(), phone=data["phone"].strip(),
        city=data["city"].strip(), device=data["device"].strip(), issue=data.get("issue", ""))
    db.session.add(item)
    db.session.commit()
    return jsonify({"message": "تم استلام الطلب", "request_id": item.id, "status": item.status}), 201

@app.post("/api/engineer-applications")
def engineer_application():
    data = request.get_json(silent=True) or {}
    required = ["name", "email", "password", "phone", "specialty", "service_area"]
    if any(not str(data.get(k) or "").strip() for k in required):
        return jsonify({"error": "أكمل جميع بيانات المهندس"}), 400
    if len(data["password"]) < 8:
        return jsonify({"error": "كلمة المرور يجب ألا تقل عن 8 أحرف"}), 400
    email = data["email"].strip().lower()
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "البريد مستخدم بالفعل"}), 409
    user = User(name=data["name"], email=email, phone=data["phone"], role="engineer",
        password_hash=generate_password_hash(data["password"]),
        specialty=data["specialty"], service_area=data["service_area"])
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": "تم إنشاء حساب المهندس", "user_id": user.id}), 201

@app.post("/api/hospital-inquiries")
def hospital_inquiry():
    data = request.get_json(silent=True) or {}
    required = ["facility", "contact", "phone", "city"]
    if any(not str(data.get(k) or "").strip() for k in required):
        return jsonify({"error": "أكمل بيانات المنشأة ووسيلة التواصل والمدينة"}), 400
    item = HospitalInquiry(facility=data["facility"], contact=data["contact"],
        phone=data["phone"], city=data["city"], details=data.get("details", ""))
    db.session.add(item)
    db.session.commit()
    return jsonify({"message": "تم استلام طلب التعاقد", "inquiry_id": item.id}), 201

@app.get("/api/admin/requests")
@role_required("admin")
def admin_requests():
    rows = ServiceRequest.query.order_by(ServiceRequest.created_at.desc()).all()
    return jsonify([{"id": x.id, "customer_name": x.customer_name, "phone": x.phone,
        "city": x.city, "device": x.device, "issue": x.issue, "status": x.status,
        "inspection_fee": x.inspection_fee, "labor_fee": x.labor_fee, "parts_fee": x.parts_fee}
        for x in rows])

@app.patch("/api/admin/requests/<int:request_id>")
@role_required("admin")
def update_request(request_id):
    item = db.session.get(ServiceRequest, request_id)
    if not item:
        return jsonify({"error": "الطلب غير موجود"}), 404
    data = request.get_json(silent=True) or {}
    if "status" in data:
        allowed = {"new", "assigned", "diagnosis", "quoted", "approved", "in_progress", "completed", "cancelled"}
        if data["status"] not in allowed:
            return jsonify({"error": "حالة غير صالحة"}), 400
        item.status = data["status"]
    for field in ("inspection_fee", "labor_fee", "parts_fee"):
        if field in data:
            value = data[field]
            if value is not None and (not isinstance(value, (int, float)) or value < 0):
                return jsonify({"error": "القيم المالية يجب أن تكون أرقاماً موجبة"}), 400
            setattr(item, field, value)
    db.session.commit()
    return jsonify({"id": item.id, "status": item.status,
        "inspection_fee": item.inspection_fee, "labor_fee": item.labor_fee, "parts_fee": item.parts_fee})

@app.get("/api/admin/hospital-inquiries")
@role_required("admin")
def admin_hospital_inquiries():
    rows = HospitalInquiry.query.order_by(HospitalInquiry.created_at.desc()).all()
    return jsonify([{"id": x.id, "facility": x.facility, "contact": x.contact,
        "phone": x.phone, "city": x.city, "details": x.details, "status": x.status} for x in rows])

with app.app_context():
    db.create_all()
    admin_email = os.environ.get("ADMIN_EMAIL")
    admin_password = os.environ.get("ADMIN_PASSWORD")
    if admin_email and admin_password and not User.query.filter_by(email=admin_email.lower()).first():
        admin = User(name="BME LINK Admin", email=admin_email.lower(), role="admin",
                     password_hash=generate_password_hash(admin_password))
        db.session.add(admin)
        db.session.commit()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
