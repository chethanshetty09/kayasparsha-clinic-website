"""
Flask Application for Kayasprasha Clinic - AI SaaS Tool
Author: Claude AI
Database: SQLite
"""

from flask import Flask, request, jsonify, send_from_directory, abort
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
import os
from datetime import datetime, timedelta
from functools import wraps
import uuid
import json
import hmac
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from werkzeug.middleware.proxy_fix import ProxyFix

# ── WhatsApp helper (lazy, never raises) ─────────────────────────────────────
def _wa():
    """
    Return a namespace of WhatsApp send functions.
    If whatsapp_service is missing or misconfigured every function returns
    { ok: False } so callers never need try/except.
    """
    try:
        import whatsapp_service as _ws
        return _ws
    except Exception as _err:  # pragma: no cover
        class _Stub:
            @staticmethod
            def _noop(**_kw):
                return {'ok': False, 'error': f'whatsapp_unavailable: {_err}'}
            send_appointment_confirmation = staticmethod(_noop.__func__)
            send_slot_booked              = staticmethod(_noop.__func__)
            send_slot_rescheduled         = staticmethod(_noop.__func__)
            send_slot_cancelled           = staticmethod(_noop.__func__)
        return _Stub()


# ====================== PATHS ======================
# Resolve the built React app location so Flask can serve the whole site
# (public marketing pages AND the /admin clinic software) from one origin.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_BUILD = os.environ.get(
    'FRONTEND_BUILD',
    os.path.normpath(os.path.join(BASE_DIR, '..', 'frontend', 'build'))
)

# Initialize Flask app — point static_folder at the React build output
app = Flask(
    __name__,
    static_folder=FRONTEND_BUILD,
    static_url_path=''
)

# Render (and most hosts) sit behind a proxy, so trust exactly one
# X-Forwarded-For hop to get the visitor's real IP for rate limiting.
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

# Resolve the DB URL first so SQLAlchemy picks up the right engine.
db_url = os.environ.get('DATABASE_URL', 'sqlite:///kayasprasha_clinic.db')
# Render serves Postgres URLs with the deprecated `postgres://` scheme
if db_url.startswith('postgres://'):
    db_url = db_url.replace('postgres://', 'postgresql://', 1)

# ── Secrets ──────────────────────────────────────────────────────────────────
# Never fall back to a fixed, publicly known key in production: anyone who
# knows it could forge an admin login token. If the env var is missing in
# production we refuse to start (Render keeps the previous deploy running).
_IS_PRODUCTION = os.environ.get('FLASK_ENV', '').lower() == 'production'
_INSECURE_DEFAULTS = {
    'dev-secret-key-change-in-production',
    'jwt-secret-key-change-in-production',
    'your-super-secret-key-change-in-production-12345',
    'your-jwt-secret-key-change-in-production-67890',
}


def _secret_from_env(name):
    value = os.environ.get(name, '').strip()
    if value and value not in _INSECURE_DEFAULTS:
        return value
    if _IS_PRODUCTION:
        raise RuntimeError(
            f'{name} is missing or set to an insecure default. '
            f'Set a long random value for {name} in the Render environment.'
        )
    # Local development only: random per-process key (logins reset on restart)
    print(f'[CONFIG WARNING] {name} not set — using a random development key.')
    return secrets.token_urlsafe(48)


# Configuration
class Config:
    SQLALCHEMY_DATABASE_URI = db_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = _secret_from_env('SECRET_KEY')
    JWT_SECRET = _secret_from_env('JWT_SECRET')
    JWT_ALGORITHM = 'HS256'
    JWT_EXPIRY_HOURS = 24
    TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID', '')
    TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN', '')
    TWILIO_PHONE = os.environ.get('TWILIO_PHONE', '')

app.config.from_object(Config)

# ── CORS: restrict to configured origins in production ──────────────────────
_cors_env = os.environ.get('CORS_ORIGINS', '')
_cors_origins = [o.strip() for o in _cors_env.split(',') if o.strip()] if _cors_env else None
if _cors_origins:
    CORS(app, origins=_cors_origins, supports_credentials=True)
else:
    # No CORS_ORIGINS set → allow all origins (safe for local dev, not for prod)
    CORS(app)

db = SQLAlchemy(app)

# ── Startup env-var validation ───────────────────────────────────────────────
def _check_env():
    """Warn at startup if critical production env vars are still defaults."""
    warnings = []
    if os.environ.get('SECRET_KEY', '').startswith('dev-secret'):
        warnings.append('SECRET_KEY is set to the insecure default — set a real value!')
    if os.environ.get('JWT_SECRET', '').startswith('jwt-secret'):
        warnings.append('JWT_SECRET is set to the insecure default — set a real value!')
    if not os.environ.get('WHATSAPP_PHONE_ID'):
        warnings.append('WHATSAPP_PHONE_ID not set — WhatsApp confirmations will be skipped.')
    if not os.environ.get('WHATSAPP_ACCESS_TOKEN'):
        warnings.append('WHATSAPP_ACCESS_TOKEN not set — WhatsApp confirmations will be skipped.')
    for w in warnings:
        print(f'[CONFIG WARNING] {w}')

_check_env()

# ====================== DATABASE MODELS ======================

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), unique=True, default=lambda: str(uuid.uuid4()))
    username = db.Column(db.String(50), unique=True, nullable=True)   # optional short login handle
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'receptionist', 'doctor', 'admin'
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'username': self.username or '',
            'email': self.email,
            'name': self.name,
            'phone': self.phone,
            'role': self.role,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat()
        }


class Patient(db.Model):
    __tablename__ = 'patients'

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    sex = db.Column(db.String(20))  # 'male', 'female', 'other'
    age = db.Column(db.Integer)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120))
    address = db.Column(db.Text)
    city = db.Column(db.String(100))
    state = db.Column(db.String(100))
    pincode = db.Column(db.String(10))
    emergency_contact = db.Column(db.String(20))
    blood_group = db.Column(db.String(10))
    allergies = db.Column(db.Text)
    registration_date = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    medical_records = db.relationship('MedicalRecord', backref='patient', lazy=True)
    invoices = db.relationship('Invoice', backref='patient', lazy=True)
    prescriptions = db.relationship('Prescription', backref='patient', lazy=True)

    def to_dict(self, include_history=False):
        data = {
            'id': self.id,
            'patient_id': self.patient_id,
            'name': self.name,
            'sex': self.sex,
            'age': self.age,
            'phone': self.phone,
            'email': self.email,
            'address': self.address,
            'city': self.city,
            'state': self.state,
            'pincode': self.pincode,
            'blood_group': self.blood_group,
            'allergies': self.allergies,
            'registration_date': self.registration_date.isoformat(),
            'created_at': self.created_at.isoformat()
        }
        if include_history:
            data['medical_records'] = [record.to_dict() for record in self.medical_records]
        return data


class MedicalRecord(db.Model):
    __tablename__ = 'medical_records'

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    visit_date = db.Column(db.DateTime, default=datetime.utcnow)
    doctor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    chief_complaint = db.Column(db.Text, nullable=False)
    previous_medical_history = db.Column(db.Text)
    family_history = db.Column(db.Text)
    current_medications = db.Column(db.Text)
    examination_findings = db.Column(db.Text)
    diagnosis = db.Column(db.Text, nullable=False)
    treatment_notes = db.Column(db.Text)
    follow_up_date = db.Column(db.DateTime)
    is_follow_up = db.Column(db.Boolean, default=False)
    previous_record_id = db.Column(db.Integer, db.ForeignKey('medical_records.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    doctor = db.relationship('User', backref='medical_records')
    prescription = db.relationship('Prescription', backref='medical_record', uselist=False)

    def to_dict(self):
        return {
            'id': self.id,
            'patient_id': self.patient_id,
            'visit_date': self.visit_date.isoformat(),
            'doctor_id': self.doctor_id,
            'chief_complaint': self.chief_complaint,
            'previous_medical_history': self.previous_medical_history,
            'family_history': self.family_history,
            'current_medications': self.current_medications,
            'examination_findings': self.examination_findings,
            'diagnosis': self.diagnosis,
            'treatment_notes': self.treatment_notes,
            'follow_up_date': self.follow_up_date.isoformat() if self.follow_up_date else None,
            'is_follow_up': self.is_follow_up,
            'created_at': self.created_at.isoformat()
        }


class Prescription(db.Model):
    __tablename__ = 'prescriptions'

    id = db.Column(db.Integer, primary_key=True)
    prescription_id = db.Column(db.String(50), unique=True, nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    medical_record_id = db.Column(db.Integer, db.ForeignKey('medical_records.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    prescription_date = db.Column(db.DateTime, default=datetime.utcnow)
    oral_medications = db.Column(db.JSON)  # Array of medications
    panchakarma_therapies = db.Column(db.JSON)  # Array of therapies
    duration_days = db.Column(db.Integer)
    dietary_advice = db.Column(db.Text)
    lifestyle_advice = db.Column(db.Text)
    precautions = db.Column(db.Text)
    pdf_generated = db.Column(db.Boolean, default=False)
    pdf_path = db.Column(db.String(255))
    is_printed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    doctor = db.relationship('User', backref='prescriptions')

    def to_dict(self):
        return {
            'id': self.id,
            'prescription_id': self.prescription_id,
            'patient_id': self.patient_id,
            'patient_name': self.patient.name if self.patient else None,
            'patient_age': self.patient.age if self.patient else None,
            'patient_sex': self.patient.sex if self.patient else None,
            'patient_phone': self.patient.phone if self.patient else None,
            'medical_record_id': self.medical_record_id,
            'doctor_id': self.doctor_id,
            'doctor_name': self.doctor.name if self.doctor else None,
            'prescription_date': self.prescription_date.isoformat(),
            'oral_medications': self.oral_medications,
            'panchakarma_therapies': self.panchakarma_therapies,
            'duration_days': self.duration_days,
            'dietary_advice': self.dietary_advice,
            'lifestyle_advice': self.lifestyle_advice,
            'precautions': self.precautions,
            'follow_up_days': self.duration_days,
            'chief_complaint': self.medical_record.chief_complaint if self.medical_record else None,
            'diagnosis': self.medical_record.diagnosis if self.medical_record else None,
            'treatment_notes': self.medical_record.treatment_notes if self.medical_record else None,
            'pdf_generated': self.pdf_generated,
            'created_at': self.created_at.isoformat()
        }


class Service(db.Model):
    __tablename__ = 'services'

    id = db.Column(db.Integer, primary_key=True)
    service_id = db.Column(db.String(50), unique=True, nullable=False)
    service_name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(50))  # 'consultation', 'panchakarma', 'other'
    price = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'service_id': self.service_id,
            'service_name': self.service_name,
            'category': self.category,
            'price': self.price,
            'description': self.description,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat()
        }


class Invoice(db.Model):
    __tablename__ = 'invoices'

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.String(50), unique=True, nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    visit_date = db.Column(db.DateTime, default=datetime.utcnow)
    doctor_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    subtotal = db.Column(db.Float, default=0)
    tax_amount = db.Column(db.Float, default=0)
    total_amount = db.Column(db.Float, default=0)
    payment_status = db.Column(db.String(20), default='pending')  # 'paid', 'pending', 'partial'
    payment_method = db.Column(db.String(50))
    issued_date = db.Column(db.DateTime, default=datetime.utcnow)
    due_date = db.Column(db.DateTime, default=lambda: datetime.utcnow() + timedelta(days=7))
    notes = db.Column(db.Text)
    is_printed = db.Column(db.Boolean, default=False)
    is_sms_sent = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    items = db.relationship('InvoiceItem', backref='invoice', lazy=True, cascade='all, delete-orphan')
    doctor = db.relationship('User', backref='invoices')

    def to_dict(self):
        return {
            'id': self.id,
            'invoice_id': self.invoice_id,
            'patient_id': self.patient_id,
            'patient_name': self.patient.name if self.patient else None,
            'patient_phone': self.patient.phone if self.patient else None,
            'patient_email': self.patient.email if self.patient else None,
            'patient_address': self.patient.address if self.patient else None,
            'doctor_name': self.doctor.name if self.doctor else None,
            'visit_date': self.visit_date.isoformat(),
            'subtotal': self.subtotal,
            'tax_amount': self.tax_amount,
            'total_amount': self.total_amount,
            'payment_status': self.payment_status,
            'payment_method': self.payment_method,
            'issued_date': self.issued_date.isoformat(),
            'items': [item.to_dict() for item in self.items],
            'created_at': self.created_at.isoformat()
        }


class InvoiceItem(db.Model):
    __tablename__ = 'invoice_items'

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoices.id'), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey('services.id'))
    quantity = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Float, nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(255))

    # Relationships
    service = db.relationship('Service', backref='invoice_items')

    def to_dict(self):
        return {
            'id': self.id,
            'invoice_id': self.invoice_id,
            'service_id': self.service_id,
            'service_name': self.service.service_name if self.service else self.description,
            'quantity': self.quantity,
            'unit_price': self.unit_price,
            'total_price': self.total_price
        }


# ====================== AUTHENTICATION MIDDLEWARE ======================

def generate_token(user_id, user_data):
    """Generate JWT token for user"""
    payload = {
        'user_id': user_id,
        'user_data': user_data,
        'exp': datetime.utcnow() + timedelta(hours=app.config['JWT_EXPIRY_HOURS']),
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, app.config['JWT_SECRET'], algorithm=app.config['JWT_ALGORITHM'])


def verify_token(token):
    """Verify JWT token"""
    try:
        payload = jwt.decode(token, app.config['JWT_SECRET'], algorithms=[app.config['JWT_ALGORITHM']])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def token_required(f):
    """Decorator to verify token"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None

        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(" ")[1]
            except IndexError:
                return jsonify({'message': 'Invalid token format'}), 401

        if not token:
            return jsonify({'message': 'Token is missing'}), 401

        payload = verify_token(token)
        if not payload or not payload.get('user_id'):
            return jsonify({'message': 'Invalid or expired token'}), 401

        # Re-check the account on every request so a deactivated user, or a
        # role change made by the admin, takes effect immediately instead of
        # only when the 24-hour token expires.
        user = User.query.filter_by(user_id=payload['user_id']).first()
        if not user or not user.is_active:
            return jsonify({'message': 'Invalid or expired token'}), 401

        user_data = user.to_dict()
        request.user_id = user.user_id                # UUID string
        request.user_db_id = user.id                  # integer PK for FK columns
        request.user_data = user_data
        request.user_role = user.role

        return f(*args, **kwargs)

    return decorated


def role_required(allowed_roles):
    """Decorator to verify user role"""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if request.user_role not in allowed_roles:
                return jsonify({'message': 'Insufficient permissions'}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator


# ====================== RATE LIMITING ======================
# Small in-memory limiter (per server worker). Stops password guessing on the
# staff login and stops bots flooding the public booking / enquiry forms,
# which would otherwise send WhatsApp messages to arbitrary numbers and fill
# the patient list with junk records.
_rate_lock = threading.Lock()
_rate_hits = defaultdict(deque)


def _client_ip():
    return request.remote_addr or 'unknown'


def _rate_limited(bucket, limit, window_seconds, record=True):
    """Return True if `bucket` has reached `limit` hits in the window."""
    now = time.monotonic()
    with _rate_lock:
        hits = _rate_hits[bucket]
        while hits and now - hits[0] > window_seconds:
            hits.popleft()
        if len(hits) >= limit:
            return True
        if record:
            hits.append(now)
        # Keep memory bounded if many different IPs show up
        if len(_rate_hits) > 10000:
            for key in [k for k, v in _rate_hits.items() if not v]:
                del _rate_hits[key]
        return False


def _record_hit(bucket):
    with _rate_lock:
        _rate_hits[bucket].append(time.monotonic())


def _clean_text(value, max_len, single_line=True):
    """Trim user input, cap its length and (optionally) drop line breaks."""
    text = (value or '')
    if not isinstance(text, str):
        text = str(text)
    text = text.strip()
    if single_line:
        text = re.sub(r'[\r\n\t]+', ' ', text)
    return text[:max_len]


def _valid_phone(phone):
    digits = re.sub(r'\D', '', phone or '')
    return 7 <= len(digits) <= 15


LOGIN_MAX_FAILURES = 10          # per IP, per 15 minutes
LOGIN_WINDOW_SECONDS = 15 * 60
PUBLIC_FORM_LIMIT = 5            # submissions per IP, per 10 minutes
PUBLIC_FORM_WINDOW_SECONDS = 10 * 60


# ====================== API ROUTES ======================

# Authentication Routes
@app.route('/api/auth/register', methods=['POST'])
@token_required
@role_required(['admin'])
def register():
    """Register a new user (admin only — use /api/users for staff creation)"""
    data = request.get_json()

    if not all(key in data for key in ['email', 'password', 'name', 'phone', 'role']):
        return jsonify({'message': 'Missing required fields'}), 400

    if data['role'] not in ('admin', 'doctor', 'receptionist'):
        return jsonify({'message': 'Invalid role'}), 400

    if User.query.filter_by(email=data['email']).first():
        return jsonify({'message': 'Email already exists'}), 400

    user = User(
        email=data['email'],
        name=data['name'],
        phone=data['phone'],
        role=data['role']
    )
    user.set_password(data['password'])

    db.session.add(user)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({'message': 'Database error creating user'}), 500

    return jsonify({
        'message': 'User registered successfully',
        'user': user.to_dict()
    }), 201


@app.route('/api/auth/login', methods=['POST'])
def login():
    """Login user — accepts username OR email in the 'email' field."""
    data = request.get_json(silent=True) or {}

    if not all(key in data for key in ['email', 'password']):
        return jsonify({'message': 'Missing email/username or password'}), 400

    fail_bucket = f'login-fail:{_client_ip()}'
    if _rate_limited(fail_bucket, LOGIN_MAX_FAILURES, LOGIN_WINDOW_SECONDS, record=False):
        return jsonify({'message': 'Too many failed login attempts. Please try again in 15 minutes.'}), 429

    identifier = str(data['email']).strip()
    # Try username first, then fall back to email
    user = User.query.filter_by(username=identifier).first()
    if not user:
        user = User.query.filter_by(email=identifier).first()

    if not user or not user.check_password(str(data['password'])):
        _record_hit(fail_bucket)
        return jsonify({'message': 'Invalid credentials'}), 401

    if not user.is_active:
        return jsonify({'message': 'User account is inactive'}), 401

    token = generate_token(user.user_id, user.to_dict())

    return jsonify({
        'message': 'Login successful',
        'token': token,
        'user': user.to_dict()
    }), 200


@app.route('/api/auth/verify', methods=['GET'])
@token_required
def verify_token_route():
    """Verify current token"""
    return jsonify({
        'message': 'Token is valid',
        'user': request.user_data
    }), 200


# ====================== USER MANAGEMENT ROUTES (Admin only) ======================

@app.route('/api/users', methods=['GET'])
@token_required
@role_required(['admin'])
def list_users():
    """List all users"""
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({'users': [u.to_dict() for u in users]}), 200


@app.route('/api/users', methods=['POST'])
@token_required
@role_required(['admin'])
def create_user():
    """Create a new staff user (admin only)"""
    data = request.get_json()

    if not all(key in data for key in ['email', 'password', 'name', 'phone', 'role']):
        return jsonify({'message': 'Missing required fields: email, password, name, phone, role'}), 400

    if data['role'] not in ('admin', 'doctor', 'receptionist'):
        return jsonify({'message': 'Invalid role. Must be admin, doctor, or receptionist'}), 400

    if User.query.filter_by(email=data['email']).first():
        return jsonify({'message': 'A user with that email already exists'}), 400

    username = data.get('username', '').strip() or None
    if username and User.query.filter_by(username=username).first():
        return jsonify({'message': 'That username is already taken'}), 400

    user = User(
        username=username,
        email=data['email'],
        name=data['name'],
        phone=data['phone'],
        role=data['role']
    )
    user.set_password(data['password'])
    db.session.add(user)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({'message': 'Database error creating user'}), 500

    return jsonify({'message': 'User created successfully', 'user': user.to_dict()}), 201


@app.route('/api/users/<user_id>', methods=['PUT'])
@token_required
@role_required(['admin'])
def update_user(user_id):
    """Update user details or toggle active status (admin only)"""
    user = User.query.filter_by(user_id=user_id).first()
    if not user:
        return jsonify({'message': 'User not found'}), 404

    data = request.get_json()

    if 'name' in data:
        user.name = data['name']
    if 'phone' in data:
        user.phone = data['phone']
    if 'role' in data:
        if data['role'] not in ('admin', 'doctor', 'receptionist'):
            return jsonify({'message': 'Invalid role'}), 400
        user.role = data['role']
    if 'is_active' in data:
        user.is_active = bool(data['is_active'])

    db.session.commit()
    return jsonify({'message': 'User updated successfully', 'user': user.to_dict()}), 200


@app.route('/api/users/<user_id>/password', methods=['PUT'])
@token_required
@role_required(['admin'])
def reset_user_password(user_id):
    """Reset a user's password (admin only)"""
    user = User.query.filter_by(user_id=user_id).first()
    if not user:
        return jsonify({'message': 'User not found'}), 404

    data = request.get_json()
    new_password = data.get('new_password', '')
    if len(new_password) < 6:
        return jsonify({'message': 'Password must be at least 6 characters'}), 400

    user.set_password(new_password)
    db.session.commit()
    return jsonify({'message': 'Password reset successfully'}), 200


# Patient Routes
@app.route('/api/patients', methods=['POST'])
@token_required
@role_required(['receptionist', 'admin', 'doctor'])
def create_patient():
    """Create a new patient"""
    data = request.get_json()

    if not all(key in data for key in ['name', 'phone']):
        return jsonify({'message': 'Missing required fields'}), 400

    # Generate unique patient ID with collision-safe retry
    from datetime import datetime
    import random
    date_str = datetime.now().strftime("%Y%m%d")
    patient_id = None
    for _ in range(10):
        candidate = f"KY-{date_str}-{random.randint(1000, 9999)}"
        if not Patient.query.filter_by(patient_id=candidate).first():
            patient_id = candidate
            break
    if not patient_id:
        return jsonify({'message': 'Could not generate unique patient ID, please retry'}), 500

    patient = Patient(
        patient_id=patient_id,
        name=data['name'],
        sex=data.get('sex'),
        age=data.get('age'),
        phone=data['phone'],
        email=data.get('email'),
        address=data.get('address'),
        city=data.get('city'),
        state=data.get('state'),
        pincode=data.get('pincode'),
        blood_group=data.get('blood_group'),
        allergies=data.get('allergies'),
        created_by=request.user_db_id
    )

    db.session.add(patient)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({'message': 'Database error creating patient'}), 500

    return jsonify({
        'message': 'Patient created successfully',
        'patient': patient.to_dict()
    }), 201


@app.route('/api/patients/<patient_id>', methods=['GET'])
@token_required
def get_patient(patient_id):
    """Get patient details"""
    patient = Patient.query.filter_by(patient_id=patient_id).first()

    if not patient:
        return jsonify({'message': 'Patient not found'}), 404

    # Receptionist can only see basic details
    include_history = request.user_role in ['doctor', 'admin']

    return jsonify(patient.to_dict(include_history=include_history)), 200


@app.route('/api/patients', methods=['GET'])
@token_required
def list_patients():
    """List all patients"""
    patients = Patient.query.all()
    return jsonify({
        'patients': [patient.to_dict() for patient in patients],
        'count': len(patients)
    }), 200


@app.route('/api/patients/<patient_id>', methods=['PUT'])
@token_required
@role_required(['receptionist', 'admin'])
def update_patient(patient_id):
    """Update patient details"""
    patient = Patient.query.filter_by(patient_id=patient_id).first()

    if not patient:
        return jsonify({'message': 'Patient not found'}), 404

    data = request.get_json()

    # Update allowed fields
    for field in ['name', 'sex', 'age', 'phone', 'email', 'address', 'city', 'state', 'pincode', 'allergies']:
        if field in data:
            setattr(patient, field, data[field])

    db.session.commit()

    return jsonify({
        'message': 'Patient updated successfully',
        'patient': patient.to_dict()
    }), 200


@app.route('/api/patients/<patient_id>', methods=['DELETE'])
@token_required
@role_required(['admin'])
def delete_patient(patient_id):
    """Delete a patient and all their records (admin only)."""
    patient = Patient.query.filter_by(patient_id=patient_id).first()
    if not patient:
        return jsonify({'message': 'Patient not found'}), 404

    # Cascade-delete child records so FK constraints don't block deletion
    MedicalRecord.query.filter_by(patient_id=patient.id).delete()
    Prescription.query.filter_by(patient_id=patient.id).delete()
    for inv in Invoice.query.filter_by(patient_id=patient.id).all():
        InvoiceItem.query.filter_by(invoice_id=inv.id).delete()
    Invoice.query.filter_by(patient_id=patient.id).delete()

    db.session.delete(patient)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'Delete failed: {str(e)}'}), 500

    return jsonify({'message': f'Patient {patient_id} deleted successfully'}), 200


# Medical Records Routes
@app.route('/api/medical-records', methods=['POST'])
@token_required
@role_required(['doctor', 'admin'])
def create_medical_record():
    """Create a new medical record"""
    data = request.get_json()

    if not all(key in data for key in ['patient_id', 'chief_complaint', 'diagnosis']):
        return jsonify({'message': 'Missing required fields: patient_id, chief_complaint, diagnosis'}), 400

    # Verify patient exists (patient_id here is the integer PK)
    patient = Patient.query.get(data['patient_id'])
    if not patient:
        return jsonify({'message': f'Patient with id {data["patient_id"]} not found'}), 404

    # Resolve doctor_id — user_db_id is set by token_required; add fallback
    # in case an old JWT token predates the user_db_id addition.
    doctor_id = request.user_db_id
    if not doctor_id:
        u = User.query.filter_by(user_id=request.user_id).first()
        doctor_id = u.id if u else None
    if not doctor_id:
        return jsonify({'message': 'Could not identify the treating doctor. Please log out and back in.'}), 400

    record = MedicalRecord(
        patient_id=data['patient_id'],
        doctor_id=doctor_id,
        chief_complaint=data['chief_complaint'],
        previous_medical_history=data.get('previous_medical_history'),
        family_history=data.get('family_history'),
        current_medications=data.get('current_medications'),
        examination_findings=data.get('examination_findings'),
        diagnosis=data['diagnosis'],
        treatment_notes=data.get('treatment_notes'),
        is_follow_up=data.get('is_follow_up', False),
        previous_record_id=data.get('previous_record_id')
    )

    db.session.add(record)
    db.session.commit()

    return jsonify({
        'message': 'Medical record created successfully',
        'record': record.to_dict()
    }), 201


@app.route('/api/medical-records/<int:record_id>', methods=['GET'])
@token_required
@role_required(['doctor', 'admin'])
def get_medical_record(record_id):
    """Get medical record"""
    record = MedicalRecord.query.get(record_id)

    if not record:
        return jsonify({'message': 'Medical record not found'}), 404

    return jsonify(record.to_dict()), 200


@app.route('/api/medical-records/patient/<int:patient_id>', methods=['GET'])
@token_required
@role_required(['doctor', 'admin'])
def get_patient_medical_records(patient_id):
    """Get all medical records for a patient"""
    records = MedicalRecord.query.filter_by(patient_id=patient_id).order_by(MedicalRecord.visit_date.desc()).all()

    return jsonify({
        'records': [record.to_dict() for record in records],
        'count': len(records)
    }), 200


# Prescription Routes
@app.route('/api/prescriptions', methods=['POST'])
@token_required
@role_required(['doctor', 'admin', 'receptionist'])
def create_prescription():
    """Create a new prescription"""
    data = request.get_json()

    if not all(key in data for key in ['patient_id', 'medical_record_id']):
        return jsonify({'message': 'Missing required fields'}), 400

    # Generate prescription ID
    import random
    from datetime import datetime
    date_str = datetime.now().strftime("%Y%m%d")
    random_suffix = str(random.randint(10000, 99999))
    prescription_id = f"RX-{date_str}-{random_suffix}"

    # Resolve doctor FK — user_db_id is set by token_required; fallback to UUID lookup
    doctor_db_id = request.user_db_id
    if doctor_db_id is None and getattr(request, 'user_id', None):
        fallback = User.query.filter_by(user_id=request.user_id).first()
        if fallback:
            doctor_db_id = fallback.id

    prescription = Prescription(
        prescription_id=prescription_id,
        patient_id=data['patient_id'],
        medical_record_id=data['medical_record_id'],
        doctor_id=doctor_db_id,
        oral_medications=data.get('oral_medications'),
        panchakarma_therapies=data.get('panchakarma_therapies'),
        duration_days=data.get('duration_days'),
        dietary_advice=data.get('dietary_advice'),
        lifestyle_advice=data.get('lifestyle_advice'),
        precautions=data.get('precautions')
    )

    db.session.add(prescription)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({'message': 'Database error creating prescription'}), 500

    return jsonify({
        'message': 'Prescription created successfully',
        'prescription': prescription.to_dict()
    }), 201


@app.route('/api/prescriptions', methods=['GET'])
@token_required
@role_required(['doctor', 'admin', 'receptionist'])
def list_prescriptions():
    """List prescriptions, optionally filtered by patient_id"""
    patient_id = request.args.get('patient_id')
    query = Prescription.query
    if patient_id:
        try:
            query = query.filter_by(patient_id=int(patient_id))
        except (ValueError, TypeError):
            return jsonify({'message': 'Invalid patient_id'}), 400
    prescriptions = query.order_by(Prescription.created_at.desc()).limit(200).all()
    return jsonify({
        'prescriptions': [p.to_dict() for p in prescriptions],
        'count': len(prescriptions)
    }), 200


@app.route('/api/prescriptions/<prescription_id>', methods=['GET'])
@token_required
def get_prescription(prescription_id):
    """Get prescription"""
    prescription = Prescription.query.filter_by(prescription_id=prescription_id).first()

    if not prescription:
        return jsonify({'message': 'Prescription not found'}), 404

    return jsonify(prescription.to_dict()), 200


# Service Routes (Admin only)
@app.route('/api/services', methods=['GET'])
@token_required
def list_services():
    """List services. Admin can pass ?all=true to include inactive ones."""
    show_all = request.args.get('all', 'false').lower() == 'true'
    role = getattr(request, 'user_role', '')
    if show_all and role == 'admin':
        services = Service.query.order_by(Service.service_name).all()
    else:
        services = Service.query.filter_by(is_active=True).order_by(Service.service_name).all()

    return jsonify({
        'services': [service.to_dict() for service in services],
        'count': len(services)
    }), 200


@app.route('/api/services', methods=['POST'])
@token_required
@role_required(['admin', 'doctor'])
def create_service():
    """Create a new service"""
    data = request.get_json()

    if not all(key in data for key in ['service_name', 'price']):
        return jsonify({'message': 'Missing required fields'}), 400

    # Generate service ID
    import random
    service_id = f"SVC-{random.randint(10000, 99999)}"

    service = Service(
        service_id=service_id,
        service_name=data['service_name'],
        category=data.get('category', 'other'),
        price=data['price'],
        description=data.get('description')
    )

    db.session.add(service)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({'message': 'Database error creating service'}), 500

    return jsonify({
        'message': 'Service created successfully',
        'service': service.to_dict()
    }), 201


@app.route('/api/services/<int:service_id>', methods=['PUT'])
@token_required
@role_required(['admin', 'doctor'])
def update_service(service_id):
    """Update service"""
    service = Service.query.get(service_id)

    if not service:
        return jsonify({'message': 'Service not found'}), 404

    data = request.get_json()

    for field in ['service_name', 'category', 'price', 'description', 'is_active']:
        if field in data:
            setattr(service, field, data[field])

    db.session.commit()

    return jsonify({
        'message': 'Service updated successfully',
        'service': service.to_dict()
    }), 200


# Invoice Routes
@app.route('/api/invoices', methods=['GET'])
@token_required
@role_required(['doctor', 'admin', 'receptionist'])
def list_invoices():
    """List all invoices"""
    patient_id = request.args.get('patient_id')
    status = request.args.get('status')
    query = Invoice.query
    if patient_id:
        try:
            query = query.filter_by(patient_id=int(patient_id))
        except (ValueError, TypeError):
            pass
    if status:
        query = query.filter_by(payment_status=status)
    invoices = query.order_by(Invoice.created_at.desc()).limit(200).all()
    return jsonify({
        'invoices': [inv.to_dict() for inv in invoices],
        'count': len(invoices)
    }), 200


@app.route('/api/invoices', methods=['POST'])
@token_required
@role_required(['doctor', 'admin', 'receptionist'])
def create_invoice():
    """Create a new invoice"""
    data = request.get_json()

    if not all(key in data for key in ['patient_id', 'items']):
        return jsonify({'message': 'Missing required fields'}), 400

    # Generate invoice ID
    import random
    from datetime import datetime
    date_str = datetime.now().strftime("%Y%m%d")
    random_suffix = str(random.randint(10000, 99999))
    invoice_id = f"INV-{date_str}-{random_suffix}"

    invoice = Invoice(
        invoice_id=invoice_id,
        patient_id=data['patient_id'],
        doctor_id=request.user_db_id,
        payment_status=data.get('payment_status', 'pending'),
        payment_method=data.get('payment_method')
    )

    subtotal = 0

    # Add invoice items
    for item_data in data['items']:
        qty        = int(item_data.get('quantity') or 1)
        unit_price = float(item_data.get('unit_price') or 0)
        total_price = qty * unit_price
        item = InvoiceItem(
            invoice=invoice,
            service_id=item_data.get('service_id'),
            quantity=qty,
            unit_price=unit_price,
            total_price=total_price,
            description=item_data.get('description')
        )
        subtotal += item.total_price
        db.session.add(item)

    discount_pct = float(data.get('discount_percent') or 0)
    discount_amount = round(subtotal * discount_pct / 100, 2)
    invoice.subtotal = subtotal
    invoice.tax_amount = 0  # tax removed
    invoice.total_amount = round(subtotal - discount_amount, 2)

    db.session.add(invoice)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({'message': 'Database error creating invoice'}), 500

    return jsonify({
        'message': 'Invoice created successfully',
        'invoice': invoice.to_dict()
    }), 201


@app.route('/api/invoices/<invoice_id>', methods=['GET'])
@token_required
def get_invoice(invoice_id):
    """Get invoice"""
    invoice = Invoice.query.filter_by(invoice_id=invoice_id).first()

    if not invoice:
        return jsonify({'message': 'Invoice not found'}), 404

    return jsonify(invoice.to_dict()), 200


@app.route('/api/invoices/<invoice_id>', methods=['PUT'])
@token_required
@role_required(['doctor', 'admin', 'receptionist'])
def update_invoice(invoice_id):
    """Update invoice payment status / method"""
    invoice = Invoice.query.filter_by(invoice_id=invoice_id).first()
    if not invoice:
        return jsonify({'message': 'Invoice not found'}), 404
    data = request.get_json() or {}
    valid_statuses = ['pending', 'paid', 'partial']
    if 'payment_status' in data:
        if data['payment_status'] not in valid_statuses:
            return jsonify({'message': f'Invalid status. Must be: {", ".join(valid_statuses)}'}), 400
        invoice.payment_status = data['payment_status']
    if 'payment_method' in data:
        invoice.payment_method = data['payment_method']
    db.session.commit()
    return jsonify({'message': 'Invoice updated', 'invoice': invoice.to_dict()}), 200


# ====================== DASHBOARD STATS ======================

@app.route('/api/stats', methods=['GET'])
@token_required
def get_stats():
    """Dashboard statistics for all roles"""
    from datetime import date, datetime, timedelta
    today       = date.today()
    today_start = datetime(today.year, today.month, today.day)
    today_end   = today_start + timedelta(days=1)

    total_patients = Patient.query.count()
    new_enquiries  = PublicAppointment.query.filter_by(status='new').count()
    today_appts    = PublicAppointment.query.filter(
        PublicAppointment.created_at >= today_start,
        PublicAppointment.created_at <  today_end
    ).count()
    pending_invoices = Invoice.query.filter_by(payment_status='pending').count()

    recent_patients = (
        Patient.query.order_by(Patient.created_at.desc()).limit(8).all()
    )

    return jsonify({
        'total_patients':    total_patients,
        'new_enquiries':     new_enquiries,
        'today_appointments': today_appts,
        'pending_invoices':  pending_invoices,
        'recent_patients':   [p.to_dict() for p in recent_patients],
    }), 200


# ====================== STAFF-SIDE PUBLIC APPOINTMENT MANAGEMENT ======================

@app.route('/api/appointments', methods=['GET'])
@token_required
@role_required(['admin', 'receptionist', 'doctor'])
def list_public_appointments_staff():
    """List all website/chatbot appointment requests for staff view"""
    status_filter = request.args.get('status')
    query = PublicAppointment.query
    if status_filter and status_filter != 'all':
        query = query.filter_by(status=status_filter)
    appointments = query.order_by(PublicAppointment.created_at.desc()).all()
    return jsonify({
        'appointments': [a.to_dict() for a in appointments],
        'count': len(appointments)
    }), 200


@app.route('/api/appointments/<int:appt_id>', methods=['PUT'])
@token_required
@role_required(['admin', 'receptionist'])
def update_public_appointment_status(appt_id):
    """Update the status of a website/chatbot appointment request"""
    appt = PublicAppointment.query.get(appt_id)
    if not appt:
        return jsonify({'message': 'Appointment not found'}), 404

    data = request.get_json() or {}
    valid_statuses = ['new', 'contacted', 'booked', 'cancelled']

    old_status = appt.status
    new_status = data.get('status', appt.status)

    if 'status' in data:
        if new_status not in valid_statuses:
            return jsonify({'message': f'Invalid status. Must be: {", ".join(valid_statuses)}'}), 400
        appt.status = new_status

    db.session.commit()

    # ── WhatsApp: notify patient when enquiry is cancelled ────────────────────
    if new_status == 'cancelled' and old_status != 'cancelled':
        try:
            _wa().send_slot_cancelled(
                name         = appt.name,
                phone        = appt.phone,
                service_name = appt.service or 'Ayurvedic Treatment',
                date         = '',   # public enquiries have no confirmed slot
                time         = '',
            )
        except Exception:
            pass  # never block the status update

    return jsonify({'message': 'Appointment updated', 'appointment': appt.to_dict()}), 200


@app.route('/api/appointments/<int:appt_id>/register-patient', methods=['POST'])
@token_required
@role_required(['admin', 'receptionist', 'doctor'])
def register_patient_from_appointment(appt_id):
    """Register a website/chatbot enquiry as a full Patient record.

    Available to all three staff roles (admin, doctor, receptionist) so
    whoever picks up a new enquiry first can register the person without
    waiting on another module. If a patient with this phone number already
    exists, returns that patient instead of creating a duplicate.
    """
    appt = PublicAppointment.query.get(appt_id)
    if not appt:
        return jsonify({'message': 'Appointment not found'}), 404

    # Already registered? (matched by phone)
    existing = Patient.query.filter_by(phone=appt.phone).first()
    if existing:
        return jsonify({
            'message': f'Already registered as patient {existing.patient_id}',
            'patient': existing.to_dict(),
            'already_registered': True
        }), 200

    import random
    date_str = datetime.now().strftime('%Y%m%d')
    patient_id = None
    for _ in range(10):
        candidate = f"KY-{date_str}-{random.randint(1000, 9999)}"
        if not Patient.query.filter_by(patient_id=candidate).first():
            patient_id = candidate
            break
    if not patient_id:
        return jsonify({'message': 'Could not generate unique patient ID, please retry'}), 500

    patient = Patient(
        patient_id=patient_id,
        name=appt.name,
        phone=appt.phone,
        email=appt.email,
        created_by=request.user_db_id
    )
    db.session.add(patient)

    # Mark the enquiry as booked once registered, unless already cancelled.
    if appt.status not in ('cancelled', 'booked'):
        appt.status = 'booked'

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({'message': 'Database error creating patient'}), 500

    return jsonify({
        'message': f'Patient registered successfully as {patient_id}',
        'patient': patient.to_dict(),
        'already_registered': False
    }), 201


# Health Check
@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'ok', 'message': 'Kayasprasha Clinic API is running'}), 200


# ─── Email helper ────────────────────────────────────────────────────────────
def _send_email(to_addr, subject, body_text):
    """
    Send a plain-text email via SMTP (configured through env vars).
    Returns (True, None) on success, (False, error_string) on failure.
    Gracefully no-ops if SMTP is not configured.
    """
    smtp_server   = os.environ.get('SMTP_SERVER', '')
    smtp_port     = int(os.environ.get('SMTP_PORT', 587))
    smtp_username = os.environ.get('SMTP_USERNAME', '')
    smtp_password = os.environ.get('SMTP_PASSWORD', '')
    from_email    = os.environ.get('SMTP_FROM_EMAIL', smtp_username)

    if not smtp_server or not smtp_username:
        print(f'[EMAIL] SMTP not configured — skipping send to {to_addr}: {subject}')
        return False, 'smtp_not_configured'

    try:
        import smtplib
        from email.mime.text import MIMEText
        msg = MIMEText(body_text, 'plain', 'utf-8')
        msg['Subject'] = subject
        msg['From']    = from_email
        msg['To']      = to_addr
        with smtplib.SMTP(smtp_server, smtp_port, timeout=15) as s:
            s.ehlo()
            s.starttls()
            s.login(smtp_username, smtp_password)
            s.sendmail(from_email, [to_addr], msg.as_string())
        return True, None
    except Exception as exc:
        print(f'[EMAIL] Send failed to {to_addr}: {exc}')
        return False, str(exc)


# ====================== PUBLIC (un-authenticated) ENDPOINTS ======================
# These power the public marketing site (e.g. the appointment form). They live
# under /api/public/* so they're easy to reason about and never collide with
# the staff-only /api/* endpoints above.

class PublicAppointment(db.Model):
    __tablename__ = 'public_appointments'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120))
    # 'service' stores the human-readable label (chatbot's free text / form pick).
    # 'service_ref_id' is a FK-by-value to services.service_id when the chatbot
    # chose a real catalog item, so the clinic software can link bookings back
    # to the corresponding Service row.
    service = db.Column(db.String(200))
    service_ref_id = db.Column(db.String(50))
    preferred_date = db.Column(db.String(20))
    message = db.Column(db.Text)
    status = db.Column(db.String(20), default='new')  # new, contacted, booked, cancelled
    whatsapp_sent = db.Column(db.Boolean, default=False)
    whatsapp_error = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'phone': self.phone,
            'email': self.email,
            'service': self.service,
            'service_ref_id': self.service_ref_id,
            'preferred_date': self.preferred_date,
            'message': self.message,
            'status': self.status,
            'whatsapp_sent': self.whatsapp_sent,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ServiceSlot(db.Model):
    """A bookable time slot on a given date."""
    __tablename__ = 'service_slots'

    id          = db.Column(db.Integer, primary_key=True)
    date        = db.Column(db.String(10), nullable=False)          # 'YYYY-MM-DD'
    time_start  = db.Column(db.String(5),  nullable=False)          # 'HH:MM'
    service_id  = db.Column(db.Integer, db.ForeignKey('services.id'), nullable=True)
    patient_id  = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=True)
    created_by  = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    booked_by   = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    notes                = db.Column(db.String(500))
    additional_services  = db.Column(db.Text, nullable=True)   # JSON list of service_ids
    status      = db.Column(db.String(20), default='available')  # available / booked / blocked
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    service = db.relationship('Service',  foreign_keys=[service_id],  backref='slots')
    patient = db.relationship('Patient',  foreign_keys=[patient_id],  backref='slots')

    def to_dict(self):
        # Resolve additional service names
        additional_names = []
        additional_ids   = []
        if self.additional_services:
            try:
                additional_ids = json.loads(self.additional_services) or []
                if additional_ids:
                    svcs = Service.query.filter(Service.id.in_(additional_ids)).all()
                    id_map = {s.id: s.service_name for s in svcs}
                    additional_names = [id_map[i] for i in additional_ids if i in id_map]
            except Exception:
                pass
        return {
            'id':                       self.id,
            'date':                     self.date,
            'time_start':               self.time_start,
            'service_id':               self.service_id,
            'service_name':             self.service.service_name if self.service else None,
            'additional_service_ids':   additional_ids,
            'additional_service_names': additional_names,
            'patient_id':               self.patient_id,
            'patient_name':             self.patient.name if self.patient else None,
            'patient_pid':              self.patient.patient_id if self.patient else None,
            'notes':                    self.notes,
            'status':                   self.status,
            'created_at':               self.created_at.isoformat(),
        }


# ====================== SLOT SCHEDULING ROUTES ======================

@app.route('/api/slots', methods=['GET'])
@token_required
def list_slots():
    """Return slots for a given date (all roles)."""
    date = request.args.get('date', datetime.utcnow().strftime('%Y-%m-%d'))
    slots = ServiceSlot.query.filter_by(date=date).order_by(ServiceSlot.time_start).all()
    return jsonify({'slots': [s.to_dict() for s in slots]}), 200


@app.route('/api/slots', methods=['POST'])
@token_required
def create_slot():
    """Create and optionally immediately book a slot.

    Any authenticated role can call this.  If patient_id is provided the slot
    is created with status='booked' in one round-trip (the normal receptionist
    workflow).  If no patient_id is given the slot is created as 'available'
    (admin / doctor planning workflow).
    """
    data = request.get_json() or {}
    date       = data.get('date')
    time_start = data.get('time_start')
    if not date or not time_start:
        return jsonify({'message': 'date and time_start are required'}), 400

    # Prevent exact duplicate slot
    existing = ServiceSlot.query.filter_by(date=date, time_start=time_start).first()
    if existing:
        # If the existing slot is already booked, reject
        if existing.status == 'booked':
            return jsonify({'message': f'Slot at {time_start} on {date} is already booked'}), 409
        # Otherwise update and re-book it
        slot = existing
    else:
        slot = ServiceSlot(
            date=date,
            time_start=time_start,
            created_by=request.user_db_id,
        )
        db.session.add(slot)

    patient_id = data.get('patient_id')
    slot.service_id = data.get('service_id')
    slot.notes      = data.get('notes', '')
    additional = data.get('additional_services')
    slot.additional_services = json.dumps(additional) if additional else None
    if patient_id:
        slot.patient_id = int(patient_id)
        slot.booked_by  = request.user_db_id
        slot.status     = 'booked'
    else:
        slot.status = 'available'

    try:
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        return jsonify({'message': f'Database error: {str(exc)}'}), 500

    # ── WhatsApp: send booking confirmation when patient is booked at creation ──
    wa_result = {'ok': False}
    if slot.status == 'booked' and slot.patient:
        try:
            pat = slot.patient
            svc_name = slot.service.service_name if slot.service else 'Ayurvedic Treatment'
            add_svcs = []
            if slot.additional_services:
                try:
                    add_ids = json.loads(slot.additional_services) or []
                    if add_ids:
                        from backend_models import Service as _S  # noqa
                        svcs = Service.query.filter(Service.id.in_(add_ids)).all()
                        add_svcs = [s.service_name for s in svcs]
                except Exception:
                    pass
            wa_result = _wa().send_slot_booked(
                name                = pat.name,
                phone               = pat.phone,
                service_name        = svc_name,
                date                = slot.date,
                time                = slot.time_start,
                additional_services = add_svcs or None,
                notes               = slot.notes or '',
            )
        except Exception as _we:
            wa_result = {'ok': False, 'error': str(_we)}

    slot_dict = slot.to_dict()
    slot_dict['whatsapp_sent'] = wa_result.get('ok', False)
    return jsonify({'message': 'Slot saved', 'slot': slot_dict}), 201


@app.route('/api/slots/<int:slot_id>', methods=['PUT'])
@token_required
def update_slot(slot_id):
    """Book, release, or modify a slot.
    - Any authenticated user can book an available slot.
    - Admin / receptionist can release or reassign booked slots.
    - Admin / doctor can block / unblock slots.
    """
    slot = ServiceSlot.query.get(slot_id)
    if not slot:
        return jsonify({'message': 'Slot not found'}), 404

    data   = request.get_json() or {}
    role   = request.user_role
    status = data.get('status', slot.status)

    # Capture pre-change state for WhatsApp reschedule message
    _old_date    = slot.date
    _old_time    = slot.time_start
    _old_patient = slot.patient          # Patient ORM object (may be None)
    _old_svc     = slot.service          # Service ORM object (may be None)
    _old_status  = slot.status

    # ── Edit mode: update fields without changing status (includes rescheduling) ──
    if data.get('edit'):
        if role not in ('admin', 'receptionist', 'doctor'):
            return jsonify({'message': 'Insufficient permissions to edit a slot'}), 403

        new_date = data.get('date', slot.date)
        new_time = data.get('time_start', slot.time_start)
        date_or_time_changed = (new_date != slot.date or new_time != slot.time_start)

        if date_or_time_changed:
            conflict = ServiceSlot.query.filter_by(
                date=new_date, time_start=new_time
            ).filter(ServiceSlot.id != slot_id).first()
            if conflict and conflict.status == 'booked':
                return jsonify({'message': f'Slot at {new_time} on {new_date} is already booked by another patient'}), 409
            slot.date       = new_date
            slot.time_start = new_time

        if 'service_id' in data:
            slot.service_id = data['service_id']
        if 'patient_id' in data:
            slot.patient_id = data['patient_id']
        if 'notes' in data:
            slot.notes = data['notes']
        if 'additional_services' in data:
            ads = data['additional_services']
            slot.additional_services = json.dumps(ads) if ads else None

        try:
            db.session.commit()
        except Exception as exc:
            db.session.rollback()
            return jsonify({'message': f'Database error: {str(exc)}'}), 500

        # WhatsApp reschedule — only if a booked slot's date/time changed
        wa_result = {'ok': False}
        if date_or_time_changed and _old_status == 'booked' and _old_patient:
            try:
                svc_name = (_old_svc.service_name if _old_svc
                            else (slot.service.service_name if slot.service else 'Ayurvedic Treatment'))
                wa_result = _wa().send_slot_rescheduled(
                    name         = _old_patient.name,
                    phone        = _old_patient.phone,
                    service_name = svc_name,
                    old_date     = _old_date,
                    old_time     = _old_time,
                    new_date     = slot.date,
                    new_time     = slot.time_start,
                )
            except Exception as _we:
                wa_result = {'ok': False, 'error': str(_we)}

        slot_dict = slot.to_dict()
        slot_dict['whatsapp_sent'] = wa_result.get('ok', False)
        return jsonify({'message': 'Slot updated', 'slot': slot_dict}), 200

    # ── Booking: any role ──────────────────────────────────────────────────────
    if status == 'booked':
        patient_id = data.get('patient_id')
        if not patient_id:
            return jsonify({'message': 'patient_id required to book a slot'}), 400
        if slot.status == 'booked':
            return jsonify({'message': 'This slot is already booked'}), 409
        slot.patient_id = patient_id
        slot.booked_by  = request.user_db_id
        slot.status     = 'booked'
        if data.get('notes') is not None:
            slot.notes = data['notes']

    # ── Release / cancel: admin or receptionist ────────────────────────────────
    elif status == 'available':
        if role not in ('admin', 'receptionist', 'doctor'):
            return jsonify({'message': 'Insufficient permissions to release a slot'}), 403
        slot.patient_id = None
        slot.booked_by  = None
        slot.status     = 'available'
        slot.notes      = data.get('notes', slot.notes or '')

    # ── Block: admin or doctor ─────────────────────────────────────────────────
    elif status == 'blocked':
        if role not in ('admin', 'doctor'):
            return jsonify({'message': 'Only admin or doctor can block a slot'}), 403
        slot.status = 'blocked'
        if data.get('notes') is not None:
            slot.notes = data['notes']

    else:
        return jsonify({'message': f'Unknown status: {status}'}), 400

    try:
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        return jsonify({'message': f'Database error: {str(exc)}'}), 500

    # ── WhatsApp post-commit ───────────────────────────────────────────────────
    wa_result = {'ok': False}
    try:
        if status == 'booked' and slot.patient:
            # Freshly booked slot — send confirmed appointment
            pat      = slot.patient
            svc_name = slot.service.service_name if slot.service else 'Ayurvedic Treatment'
            add_svcs = []
            if slot.additional_services:
                try:
                    add_ids = json.loads(slot.additional_services) or []
                    if add_ids:
                        svcs = Service.query.filter(Service.id.in_(add_ids)).all()
                        add_svcs = [s.service_name for s in svcs]
                except Exception:
                    pass
            wa_result = _wa().send_slot_booked(
                name                = pat.name,
                phone               = pat.phone,
                service_name        = svc_name,
                date                = slot.date,
                time                = slot.time_start,
                additional_services = add_svcs or None,
                notes               = slot.notes or '',
            )

        elif status == 'available' and _old_status == 'booked' and _old_patient:
            # Slot released = appointment cancelled — notify the patient
            svc_name = _old_svc.service_name if _old_svc else 'Ayurvedic Treatment'
            wa_result = _wa().send_slot_cancelled(
                name         = _old_patient.name,
                phone        = _old_patient.phone,
                service_name = svc_name,
                date         = _old_date,
                time         = _old_time,
            )
    except Exception as _we:
        wa_result = {'ok': False, 'error': str(_we)}

    slot_dict = slot.to_dict()
    slot_dict['whatsapp_sent'] = wa_result.get('ok', False)
    return jsonify({'message': 'Slot updated', 'slot': slot_dict}), 200


@app.route('/api/slots/<int:slot_id>', methods=['DELETE'])
@token_required
def delete_slot(slot_id):
    """Delete / release a slot.
    - Receptionist can only delete booked slots (releasing them back to available).
    - Admin / doctor can delete any slot.
    """
    slot = ServiceSlot.query.get(slot_id)
    if not slot:
        return jsonify({'message': 'Slot not found'}), 404
    role = request.user_role
    if role not in ('admin', 'doctor') and slot.status != 'booked':
        return jsonify({'message': 'Insufficient permissions to delete this slot'}), 403
    db.session.delete(slot)
    db.session.commit()
    return jsonify({'message': 'Slot deleted'}), 200


@app.route('/api/public/services', methods=['GET'])
def public_services():
    """Public, un-authenticated catalogue of bookable services.

    Used by the website chatbot to list services to the visitor. Inactive
    services are omitted. Sensitive fields (e.g. internal notes) are not
    included — we only expose what the public needs to make a booking.
    """
    services = Service.query.filter_by(is_active=True).order_by(Service.category, Service.service_name).all()
    return jsonify({
        'services': [{
            'service_id': s.service_id,
            'service_name': s.service_name,
            'category': s.category,
            'price': s.price,
            'description': s.description or '',
        } for s in services]
    }), 200


@app.route('/api/public/enquiry', methods=['POST'])
def public_enquiry():
    """Accept a general enquiry from the public website and email it to the clinic."""
    data = request.get_json(silent=True) or {}

    name    = _clean_text(data.get('name'), 120)
    phone   = _clean_text(data.get('phone'), 20)
    email   = _clean_text(data.get('email'), 120)
    message = _clean_text(data.get('message'), 3000, single_line=False)

    if not name or not phone or not message:
        return jsonify({'message': 'name, phone, and message are required'}), 400
    if not _valid_phone(phone):
        return jsonify({'message': 'Please enter a valid phone number.'}), 400
    if _rate_limited(f'enquiry:{_client_ip()}', PUBLIC_FORM_LIMIT, PUBLIC_FORM_WINDOW_SECONDS):
        return jsonify({'message': 'Too many enquiries from this connection. Please call or WhatsApp us instead.'}), 429

    # Compose email body
    body = (
        f"New enquiry received from the KayaSparsha website.\n"
        f"{'─' * 48}\n"
        f"Name    : {name}\n"
        f"Phone   : {phone}\n"
        f"Email   : {email or '(not provided)'}\n"
        f"{'─' * 48}\n"
        f"Message :\n{message}\n"
        f"{'─' * 48}\n"
        f"Received at: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}\n"
    )

    support_email = os.environ.get('CLINIC_EMAIL', 'support@kayasparsha.com')
    sent, err = _send_email(
        to_addr=support_email,
        subject=f"[KayaSparsha Enquiry] {name} – {phone}",
        body_text=body
    )

    # Always return success to the visitor — even if email isn't configured yet
    # the enquiry is logged to server output so it's not silently lost.
    if not sent:
        print(f'[ENQUIRY] Email not sent ({err}). Details: {name} | {phone} | {email} | {message[:80]}')

    return jsonify({
        'message': 'Enquiry received. We will get back to you shortly.',
        'email_sent': sent
    }), 201


@app.route('/api/public/appointments', methods=['POST'])
def public_appointment():
    """Accept an appointment request from the public website chatbot/form.

    Accepts either `service_id` (catalog pick) or free-text `service`.
    If `service_id` is provided we look up the real service name for the
    WhatsApp confirmation and for display in the clinic software.
    """
    # Lazy import WhatsApp helper. If the module (or its deps like `requests`)
    # isn't available, we still want bookings to succeed — just skip the
    # confirmation send and let staff follow up manually.
    try:
        from whatsapp_service import send_appointment_confirmation
    except Exception as _wa_import_err:  # pragma: no cover - defensive
        def send_appointment_confirmation(**_kw):
            return {'ok': False, 'error': f'whatsapp_unavailable: {_wa_import_err}'}

    data = request.get_json(silent=True) or {}
    name = _clean_text(data.get('name'), 120)
    phone = _clean_text(data.get('phone'), 20)
    service_id = _clean_text(data.get('service_id'), 50) or None
    service_text = _clean_text(data.get('service'), 200)

    # Resolve the service label from catalog if service_id is provided
    service_label = service_text
    service_row = None
    if service_id:
        service_row = Service.query.filter_by(service_id=service_id, is_active=True).first()
        if service_row:
            service_label = service_row.service_name
        else:
            # Unknown service_id — still accept the booking but flag it
            service_label = service_text or service_id

    if not name or not phone or not service_label:
        return jsonify({'message': 'Name, phone and service are required.'}), 400
    if not _valid_phone(phone):
        return jsonify({'message': 'Please enter a valid phone number.'}), 400
    if _rate_limited(f'booking:{_client_ip()}', PUBLIC_FORM_LIMIT, PUBLIC_FORM_WINDOW_SECONDS):
        return jsonify({'message': 'Too many booking requests from this connection. Please call or WhatsApp us instead.'}), 429

    raw_date = _clean_text(data.get('date'), 10) or None
    raw_time = _clean_text(data.get('time'), 5) or None

    # Combine date + time into a single display string for storage / WhatsApp.
    # e.g. "2026-04-19 at 11:00", "2026-04-19", "11:00", or None.
    if raw_date and raw_time:
        preferred_date = f"{raw_date} at {raw_time}"
    elif raw_date:
        preferred_date = raw_date
    elif raw_time:
        preferred_date = raw_time
    else:
        preferred_date = None

    appt = PublicAppointment(
        name=name,
        phone=phone,
        email=_clean_text(data.get('email'), 120) or None,
        service=service_label[:200],
        service_ref_id=service_row.service_id if service_row else None,
        preferred_date=preferred_date,
        message=_clean_text(data.get('message'), 3000, single_line=False) or None,
    )
    db.session.add(appt)
    db.session.commit()

    # ── Auto-create a patient record if this phone number isn't registered yet ──
    # This gives the chatbot booking a KY-ID immediately so the doctor can look
    # them up before the receptionist has a chance to register them manually.
    auto_patient_id = None
    try:
        existing = Patient.query.filter_by(phone=phone).first()
        if not existing:
            import random as _rnd
            date_str = datetime.now().strftime('%Y%m%d')
            pat_id = f"KY-{date_str}-{_rnd.randint(1000, 9999)}"
            # Ensure uniqueness in the unlikely case of a collision
            while Patient.query.filter_by(patient_id=pat_id).first():
                pat_id = f"KY-{date_str}-{_rnd.randint(1000, 9999)}"
            new_patient = Patient(
                patient_id=pat_id,
                name=name,
                phone=phone,
                email=_clean_text(data.get('email'), 120) or None,
            )
            db.session.add(new_patient)
            db.session.commit()
            auto_patient_id = pat_id
        else:
            auto_patient_id = existing.patient_id
    except Exception as _pe:
        # Never let patient-creation failure block the booking confirmation
        pass

    # Fire WhatsApp confirmation — never let a send failure break the booking.
    wa_result = send_appointment_confirmation(
        name=name, phone=phone,
        service_name=service_label,
        preferred_date=preferred_date,
    )
    appt.whatsapp_sent = bool(wa_result.get('ok'))
    appt.whatsapp_error = None if wa_result.get('ok') else (wa_result.get('error') or '')[:500]
    db.session.commit()

    return jsonify({
        'message': 'Appointment request received. We will confirm shortly.',
        'id': appt.id,
        # The patient ID is deliberately NOT returned: anyone could type in a
        # phone number and learn whether that person is a clinic patient.
        'whatsapp_sent': appt.whatsapp_sent,
        # Expose a hint so the UI can tell the user what to expect
        'whatsapp_hint': (
            'A confirmation has been sent to your WhatsApp.' if appt.whatsapp_sent
            else 'Our team will reach out on WhatsApp or call shortly.'
        ),
    }), 201


# ====================== REPORTS EXPORT ======================

@app.route('/api/reports/export', methods=['GET'])
@token_required
@role_required(['admin'])
def export_report():
    """Generate and return an Excel (.xlsx) report for the given data type."""
    report_type = request.args.get('type', '').strip()
    valid_types = {'patients', 'medical_records', 'invoices', 'prescriptions'}
    if report_type not in valid_types:
        return jsonify({'message': f'Invalid report type. Must be one of: {", ".join(valid_types)}'}), 400

    try:
        import io
        import csv

        output = io.StringIO()
        writer = csv.writer(output)

        if report_type == 'patients':
            writer.writerow(['Patient ID', 'Name', 'Age', 'Sex', 'Phone', 'Email',
                             'Blood Group', 'Address', 'Registered On'])
            for p in Patient.query.order_by(Patient.created_at.desc()).all():
                writer.writerow([
                    p.patient_id, p.name, p.age or '', p.sex or '',
                    p.phone or '', p.email or '', p.blood_group or '',
                    p.address or '', p.created_at.strftime('%Y-%m-%d %H:%M') if p.created_at else ''
                ])

        elif report_type == 'medical_records':
            writer.writerow(['Record ID', 'Patient ID', 'Patient Name', 'Doctor',
                             'Chief Complaint', 'Diagnosis', 'Date'])
            for r in MedicalRecord.query.order_by(MedicalRecord.created_at.desc()).all():
                patient = Patient.query.get(r.patient_id)
                doctor  = User.query.get(r.doctor_id)
                writer.writerow([
                    r.id,
                    patient.patient_id if patient else '',
                    patient.name if patient else '',
                    doctor.name if doctor else '',
                    r.chief_complaint or '', r.diagnosis or '',
                    r.created_at.strftime('%Y-%m-%d %H:%M') if r.created_at else ''
                ])

        elif report_type == 'invoices':
            writer.writerow(['Invoice ID', 'Patient ID', 'Patient Name', 'Total (₹)',
                             'Discount (₹)', 'Tax (₹)', 'Grand Total (₹)',
                             'Payment Status', 'Payment Method', 'Date'])
            for inv in Invoice.query.order_by(Invoice.created_at.desc()).all():
                patient = Patient.query.get(inv.patient_id)
                writer.writerow([
                    inv.invoice_id,
                    patient.patient_id if patient else '',
                    patient.name if patient else '',
                    inv.total_amount or 0,
                    inv.discount or 0,
                    inv.tax or 0,
                    inv.grand_total or 0,
                    inv.payment_status or '',
                    inv.payment_method or '',
                    inv.created_at.strftime('%Y-%m-%d %H:%M') if inv.created_at else ''
                ])

        elif report_type == 'prescriptions':
            writer.writerow(['Prescription ID', 'Patient ID', 'Patient Name',
                             'Doctor', 'Medications', 'Duration (Days)', 'Date'])
            for rx in Prescription.query.order_by(Prescription.created_at.desc()).all():
                patient = Patient.query.get(rx.patient_id)
                doctor  = User.query.get(rx.doctor_id)
                writer.writerow([
                    rx.prescription_id,
                    patient.patient_id if patient else '',
                    patient.name if patient else '',
                    doctor.name if doctor else '',
                    rx.oral_medications or '',
                    rx.duration_days or '',
                    rx.created_at.strftime('%Y-%m-%d %H:%M') if rx.created_at else ''
                ])

        # Return as CSV download (works without openpyxl dependency)
        output.seek(0)
        from flask import Response
        filename = f'{report_type}_report_{datetime.utcnow().strftime("%Y%m%d")}.csv'
        return Response(
            output.getvalue(),
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment; filename="{filename}"'}
        )

    except Exception as e:
        return jsonify({'message': f'Report generation failed: {str(e)}'}), 500


# ====================== MARKETING AGENT INTEGRATION ======================
# The marketing agent (marketing_agent/) runs on a separate machine and talks
# to this backend over HTTP:
#   1. Agent generates a post  → POST /api/marketing/agent/posts  (draft)
#   2. Admin reviews in /admin → approve / reject / edit caption
#   3. Agent polls              → GET  /api/marketing/agent/posts?status=approved
#   4. Agent publishes          → PATCH /api/marketing/agent/posts/<id>
# Agent endpoints authenticate with the X-Marketing-Key header (MARKETING_API_KEY
# env var). Admin endpoints use the normal JWT auth.

MARKETING_API_KEY = os.environ.get('MARKETING_API_KEY', '')

MARKETING_POST_STATUSES = (
    'pending_review', 'approved', 'rejected', 'publishing', 'published', 'failed'
)


class MarketingPost(db.Model):
    __tablename__ = 'marketing_posts'

    id           = db.Column(db.Integer, primary_key=True)
    agent_run_id = db.Column(db.Integer)                     # pipeline_run id on the agent side
    topic        = db.Column(db.String(255))
    caption      = db.Column(db.Text)                        # Instagram caption
    hashtags     = db.Column(db.Text)
    fb_caption   = db.Column(db.Text)
    story_text   = db.Column(db.Text)
    image_paths  = db.Column(db.Text)                        # JSON list — local paths on agent machine
    thumbnails   = db.Column(db.Text)                        # JSON list — base64 data URIs for admin preview
    status       = db.Column(db.String(32), default='pending_review', index=True)
    review_note  = db.Column(db.Text)                        # admin feedback (esp. on reject)
    reviewed_by  = db.Column(db.String(120))
    reviewed_at  = db.Column(db.DateTime)
    published_at = db.Column(db.DateTime)
    publish_result = db.Column(db.Text)                      # JSON from publisher (post ids, permalinks)
    error        = db.Column(db.Text)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self, include_thumbnails=True):
        d = {
            'id': self.id,
            'agent_run_id': self.agent_run_id,
            'topic': self.topic,
            'caption': self.caption,
            'hashtags': self.hashtags,
            'fb_caption': self.fb_caption,
            'story_text': self.story_text,
            'image_paths': json.loads(self.image_paths) if self.image_paths else [],
            'status': self.status,
            'review_note': self.review_note,
            'reviewed_by': self.reviewed_by,
            'reviewed_at': self.reviewed_at.isoformat() if self.reviewed_at else None,
            'published_at': self.published_at.isoformat() if self.published_at else None,
            'publish_result': json.loads(self.publish_result) if self.publish_result else None,
            'error': self.error,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if include_thumbnails:
            d['thumbnails'] = json.loads(self.thumbnails) if self.thumbnails else []
        return d


class MarketingLog(db.Model):
    __tablename__ = 'marketing_logs'

    id         = db.Column(db.Integer, primary_key=True)
    agent      = db.Column(db.String(64))
    level      = db.Column(db.String(16), default='info')
    message    = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'agent': self.agent,
            'level': self.level,
            'message': self.message,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


def marketing_key_required(f):
    """Auth decorator for agent-facing marketing endpoints."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not MARKETING_API_KEY:
            return jsonify({'message': 'Marketing API not configured on server'}), 503
        supplied = request.headers.get('X-Marketing-Key', '')
        if not hmac.compare_digest(supplied.encode(), MARKETING_API_KEY.encode()):
            return jsonify({'message': 'Invalid marketing API key'}), 401
        return f(*args, **kwargs)
    return decorated


# ── Agent-facing endpoints (X-Marketing-Key) ──────────────────────────────────

@app.route('/api/marketing/agent/posts', methods=['POST'])
@marketing_key_required
def marketing_agent_create_post():
    data = request.get_json(silent=True) or {}
    if not data.get('caption'):
        return jsonify({'message': 'caption is required'}), 400
    post = MarketingPost(
        agent_run_id = data.get('agent_run_id'),
        topic        = (data.get('topic') or '')[:255],
        caption      = data.get('caption', ''),
        hashtags     = data.get('hashtags', ''),
        fb_caption   = data.get('fb_caption', ''),
        story_text   = data.get('story_text', ''),
        image_paths  = json.dumps(data.get('image_paths', [])),
        thumbnails   = json.dumps(data.get('thumbnails', [])),
        status       = 'pending_review',
    )
    db.session.add(post)
    db.session.commit()
    return jsonify({'message': 'Draft created', 'post': post.to_dict(include_thumbnails=False)}), 201


@app.route('/api/marketing/agent/posts', methods=['GET'])
@marketing_key_required
def marketing_agent_list_posts():
    status = request.args.get('status', 'approved')
    posts = (MarketingPost.query
             .filter_by(status=status)
             .order_by(MarketingPost.id.asc())
             .limit(20).all())
    return jsonify({'posts': [p.to_dict(include_thumbnails=False) for p in posts]})


@app.route('/api/marketing/agent/posts/<int:post_id>', methods=['PATCH'])
@marketing_key_required
def marketing_agent_update_post(post_id):
    post = MarketingPost.query.get(post_id)
    if not post:
        return jsonify({'message': 'Post not found'}), 404
    data = request.get_json(silent=True) or {}
    new_status = data.get('status')
    if new_status:
        if new_status not in ('publishing', 'published', 'failed'):
            return jsonify({'message': 'Agent may only set publishing/published/failed'}), 400
        # Simple claim semantics: only one worker moves approved → publishing
        if new_status == 'publishing' and post.status != 'approved':
            return jsonify({'message': f'Post is {post.status}, not approved'}), 409
        post.status = new_status
        if new_status == 'published':
            post.published_at = datetime.utcnow()
    if 'publish_result' in data:
        post.publish_result = json.dumps(data['publish_result'])
    if 'error' in data:
        post.error = data['error']
    db.session.commit()
    return jsonify({'message': 'Updated', 'post': post.to_dict(include_thumbnails=False)})


@app.route('/api/marketing/agent/logs', methods=['POST'])
@marketing_key_required
def marketing_agent_push_logs():
    data = request.get_json(silent=True) or {}
    entries = data.get('logs', [])
    for e in entries[:100]:
        db.session.add(MarketingLog(
            agent   = (e.get('agent') or 'agent')[:64],
            level   = (e.get('level') or 'info')[:16],
            message = e.get('message', ''),
        ))
    db.session.commit()
    return jsonify({'message': f'{min(len(entries),100)} log entries saved'}), 201


# ── Admin-facing endpoints (JWT) ──────────────────────────────────────────────

@app.route('/api/marketing/posts', methods=['GET'])
@token_required
def marketing_list_posts():
    status = request.args.get('status')
    q = MarketingPost.query
    if status:
        q = q.filter_by(status=status)
    posts = q.order_by(MarketingPost.id.desc()).limit(int(request.args.get('limit', 50))).all()
    return jsonify({'posts': [p.to_dict() for p in posts]})


@app.route('/api/marketing/posts/<int:post_id>', methods=['PATCH'])
@token_required
def marketing_review_post(post_id):
    post = MarketingPost.query.get(post_id)
    if not post:
        return jsonify({'message': 'Post not found'}), 404
    data = request.get_json(silent=True) or {}

    # Caption/hashtag edits allowed any time before publish
    if post.status in ('pending_review', 'approved', 'rejected', 'failed'):
        for field in ('caption', 'hashtags', 'fb_caption', 'story_text'):
            if field in data:
                setattr(post, field, data[field])

    action = data.get('action')
    if action:
        if action == 'approve' and post.status in ('pending_review', 'rejected', 'failed'):
            post.status = 'approved'
            post.error = None
        elif action == 'reject' and post.status in ('pending_review', 'approved'):
            post.status = 'rejected'
        else:
            return jsonify({'message': f'Cannot {action} a {post.status} post'}), 409
        post.reviewed_by = (request.user_data.get('name')
                            or request.user_data.get('username') or 'admin')
        post.reviewed_at = datetime.utcnow()
        if 'review_note' in data:
            post.review_note = data['review_note']

    db.session.commit()
    return jsonify({'message': 'Saved', 'post': post.to_dict()})


@app.route('/api/marketing/logs', methods=['GET'])
@token_required
def marketing_list_logs():
    logs = (MarketingLog.query.order_by(MarketingLog.id.desc())
            .limit(int(request.args.get('limit', 80))).all())
    return jsonify({'logs': [l.to_dict() for l in logs]})


@app.route('/api/marketing/summary', methods=['GET'])
@token_required
def marketing_summary():
    counts = {s: MarketingPost.query.filter_by(status=s).count()
              for s in MARKETING_POST_STATUSES}
    last_log = MarketingLog.query.order_by(MarketingLog.id.desc()).first()
    last_pub = (MarketingPost.query.filter_by(status='published')
                .order_by(MarketingPost.published_at.desc()).first())
    return jsonify({
        'counts': counts,
        'total': sum(counts.values()),
        'last_agent_activity': last_log.created_at.isoformat() if last_log else None,
        'last_published_at': (last_pub.published_at.isoformat()
                              if last_pub and last_pub.published_at else None),
    })


# ====================== SEO: robots.txt + sitemap.xml ======================
# Served by Flask (not the React build) so crawlers always get real files
# instead of the SPA shell. Must be declared BEFORE the catch-all below.

SITE_URL = 'https://www.kayasparshaclinic.com'

# Public routes → (path, priority, changefreq). Keep in sync with App.jsx.
PUBLIC_ROUTES = [
    ('/',           '1.0', 'weekly'),
    ('/about',      '0.8', 'monthly'),
    ('/services',   '0.9', 'monthly'),
    ('/treatments', '0.9', 'monthly'),
    ('/packages',   '0.8', 'monthly'),
    ('/doctor',     '0.7', 'monthly'),
    ('/contact',    '0.8', 'monthly'),
    ('/enquiry',    '0.6', 'monthly'),
]


@app.after_request
def _security_headers(response):
    """Basic browser protections for every response."""
    response.headers.setdefault('X-Content-Type-Options', 'nosniff')
    # Stops other sites embedding the clinic software in a hidden frame
    response.headers.setdefault('X-Frame-Options', 'SAMEORIGIN')
    response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
    return response


@app.route('/robots.txt')
def robots_txt():
    body = (
        'User-agent: *\n'
        'Allow: /\n'
        'Disallow: /admin\n'
        'Disallow: /admin/\n'
        'Disallow: /api/\n'
        '\n'
        f'Sitemap: {SITE_URL}/sitemap.xml\n'
    )
    return body, 200, {'Content-Type': 'text/plain; charset=utf-8'}


@app.route('/sitemap.xml')
def sitemap_xml():
    from datetime import date
    lastmod = date.today().isoformat()
    urls = ''.join(
        '  <url>\n'
        f'    <loc>{SITE_URL}{path}</loc>\n'
        f'    <lastmod>{lastmod}</lastmod>\n'
        f'    <changefreq>{freq}</changefreq>\n'
        f'    <priority>{prio}</priority>\n'
        '  </url>\n'
        for path, prio, freq in PUBLIC_ROUTES
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'{urls}'
        '</urlset>\n'
    )
    return xml, 200, {'Content-Type': 'application/xml; charset=utf-8'}


# ====================== FRONTEND SERVING (catch-all) ======================
# Serves the built React app for every non-/api path, so:
#   kayasparshaclinic.com            → public marketing site (React)
#   kayasparshaclinic.com/about      → public marketing site (React)
#   kayasparshaclinic.com/admin      → clinic software login (React)
#   kayasparshaclinic.com/admin/...  → clinic software (React)
#
# Important: this must come AFTER all /api/* routes are declared.

@app.route('/')
def serve_index():
    index_path = os.path.join(FRONTEND_BUILD, 'index.html')
    if not os.path.isfile(index_path):
        return (
            '<h1>Frontend not built yet</h1>'
            '<p>Run <code>cd frontend && npm install && npm run build</code> '
            'then restart the Flask server.</p>'
        ), 200
    return send_from_directory(FRONTEND_BUILD, 'index.html')


@app.route('/<path:path>')
def serve_frontend(path):
    # Never swallow API routes (defensive — /api/* is already handled above).
    if path.startswith('api/'):
        abort(404)

    # Serve real static files if they exist (js/css/images/favicon/etc).
    full_path = os.path.join(FRONTEND_BUILD, path)
    if os.path.isfile(full_path):
        return send_from_directory(FRONTEND_BUILD, path)

    # Otherwise return index.html so client-side React Router can handle
    # deep links like /services, /admin/patients, etc.
    index_path = os.path.join(FRONTEND_BUILD, 'index.html')
    if os.path.isfile(index_path):
        return send_from_directory(FRONTEND_BUILD, 'index.html')

    abort(404)


# Error Handlers
@app.errorhandler(404)
def not_found(error):
    # For unknown API paths, return JSON. Frontend paths are handled above.
    if request.path.startswith('/api/'):
        return jsonify({'message': 'Resource not found'}), 404
    # Non-api 404: still serve index.html so React Router owns the route.
    index_path = os.path.join(FRONTEND_BUILD, 'index.html')
    if os.path.isfile(index_path):
        return send_from_directory(FRONTEND_BUILD, 'index.html')
    return jsonify({'message': 'Resource not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'message': 'Internal server error'}), 500


# ====================== DATABASE INITIALIZATION ======================

def _auto_migrate():
    """Add any model columns that are missing from existing tables.

    db.create_all() only creates tables that don't exist yet — it never alters
    tables that are already there. Over time the models gain new nullable
    columns (e.g. patients.age/sex, medical_records.is_follow_up,
    prescriptions.pdf_generated, etc.) and on a deployment with a pre-existing
    database those columns never get added, causing every INSERT to that table
    to fail with a "column does not exist" 500 error — even though the code
    and permissions are completely correct. This is a lightweight, no-Alembic
    schema sync that keeps existing databases (SQLite or Postgres) in step
    with the current models. Safe to run on every startup — it's a no-op once
    columns exist.
    """
    try:
        inspector = db.inspect(db.engine)
        existing_tables = set(inspector.get_table_names())
        for mapper in db.Model.registry.mappers:
            table = mapper.local_table
            if table is None or table.name not in existing_tables:
                continue
            existing_cols = {c['name'] for c in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name in existing_cols:
                    continue
                try:
                    col_type = column.type.compile(dialect=db.engine.dialect)
                except Exception as e:
                    print(f"[AUTO-MIGRATE] Could not determine type for "
                          f"{table.name}.{column.name}: {e}")
                    continue
                ddl = f'ALTER TABLE {table.name} ADD COLUMN {column.name} {col_type}'
                try:
                    with db.engine.connect() as conn:
                        conn.execute(db.text(ddl))
                        conn.commit()
                    print(f"[AUTO-MIGRATE] Added missing column {table.name}.{column.name}")
                except Exception as e:
                    print(f"[AUTO-MIGRATE] Failed to add {table.name}.{column.name}: {e}")
    except Exception as e:
        print(f"[AUTO-MIGRATE] Skipped: {e}")


def init_db():
    """Initialize database with tables and sample data"""
    with app.app_context():
        db.create_all()

        # Add username column if it doesn't exist yet (safe on both SQLite and Postgres)
        try:
            with db.engine.connect() as conn:
                if db_url.startswith('sqlite'):
                    conn.execute(db.text('ALTER TABLE users ADD COLUMN username VARCHAR(50) UNIQUE'))
                else:
                    conn.execute(db.text('ALTER TABLE users ADD COLUMN IF NOT EXISTS username VARCHAR(50) UNIQUE'))
                conn.commit()
        except Exception:
            pass  # Column already exists — ignore

        # Sync any other columns added to models since the DB was first created
        # (e.g. patients.age/sex, medical_records.is_follow_up, prescriptions.*)
        _auto_migrate()

        # Create default admin user if doesn't exist
        admin = User.query.filter_by(email='admin@kayasprasha.com').first()
        if not admin:
            admin = User(
                email='admin@kayasprasha.com',
                name='Admin User',
                phone='9999999999',
                role='admin'
            )
            default_pw = os.environ.get('ADMIN_DEFAULT_PASSWORD')
            if not default_pw:
                import secrets
                default_pw = secrets.token_urlsafe(12)
                print(f"[WARN] ADMIN_DEFAULT_PASSWORD env var not set. "
                      f"Generated one-time admin password: {default_pw}")
            admin.set_password(default_pw)
            db.session.add(admin)

        # Clinic services & package price list (per Clinic Package Details — June 2026)
        services_data = [
            # Consultations
            ('Consultation', 'consultation', 500),

            # Daily Therapies
            ('Abhyanga + Steam', 'daily_therapy', 1200),
            ('Padabhyanga', 'daily_therapy', 500),
            ('Shiro Abhyanga', 'daily_therapy', 500),
            ('Udwartana + Steam', 'daily_therapy', 1800),

            # Head & Stress Management Therapies
            ('Shirodhara (Takra/Oil)', 'head_stress', 1500),
            ('Shiropichu', 'head_stress', 800),
            ('Shirovasti', 'head_stress', 1800),
            ('Nasya', 'head_stress', 600),
            ('Head-Neck-Shoulder Therapy', 'head_stress', 800),

            # Basti Procedures
            ('Matra Basti', 'basti', 600),
            ('Anuvasana Basti', 'basti', 800),
            ('Kashaya Basti', 'basti', 1200),
            ('Yoga Basti Package (8 days)', 'basti', 8000),

            # Localized Basti Therapies
            ('Kati Basti', 'localized_basti', 600),
            ('Greeva Basti', 'localized_basti', 600),
            ('Janu Basti', 'localized_basti', 800),
            ('Netra Tarpana', 'localized_basti', 1000),

            # Kizhi Therapies (priced by body area — local / full body)
            ('Patra Pinda Sweda (Local)', 'kizhi', 500),
            ('Patra Pinda Sweda (Full Body)', 'kizhi', 1200),
            ('Choorna Pinda Sweda (Local)', 'kizhi', 500),
            ('Choorna Pinda Sweda (Full Body)', 'kizhi', 1200),
            ('Njavarakizhi (Local)', 'kizhi', 800),
            ('Njavarakizhi (Full Body)', 'kizhi', 2000),

            # Classical Panchakarma Procedures
            ('Vamana', 'panchakarma', 8000),
            ('Virechana', 'panchakarma', 10000),
            ('Nasya Course', 'panchakarma', 4000),

            # High-Demand Package Combos
            ('Stress Relief Package', 'package', 7999),
            ('Back Pain Package', 'package', 9999),
            ('Weight Loss Package', 'package', 14999),
            ("Women's Wellness Package", 'package', 15999),
            ('7-Day Panchakarma Detox (Launch Offer)', 'package', 9999),
            ('Garbha Samskara Package', 'package', 12999),
        ]

        active_names = {name for name, _, _ in services_data}

        existing_service_ids = {row[0] for row in db.session.query(Service.service_id).all()}

        def _unique_service_id(name: str, price: float) -> str:
            import re
            slug = re.sub(r'[^A-Z0-9]', '', name.upper())[:6] or 'SVC'
            base = f"SVC-{slug}-{int(price)}"
            candidate = base
            suffix = 1
            while candidate in existing_service_ids:
                suffix += 1
                candidate = f"{base}-{suffix}"
            existing_service_ids.add(candidate)
            return candidate

        for service_name, category, price in services_data:
            existing = Service.query.filter_by(service_name=service_name).first()
            if existing:
                # Keep prices/categories in sync with the latest price list
                existing.price = price
                existing.category = category
                existing.is_active = True
            else:
                service = Service(
                    service_id=_unique_service_id(service_name, price),
                    service_name=service_name,
                    category=category,
                    price=price
                )
                db.session.add(service)

        # Deactivate any old services that are no longer offered
        for old_service in Service.query.filter(~Service.service_name.in_(active_names)).all():
            old_service.is_active = False

        db.session.commit()
        print("Database initialized successfully!")


init_db()
if __name__ == '__main__':
    # Use FLASK_DEBUG=true env var for debug mode — never enable in production
    # host='0.0.0.0' is intentional for containerised / Render deploys  # nosec B104
    _debug = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    _port = int(os.environ.get('PORT', 5000))
    app.run(debug=_debug, host='0.0.0.0', port=_port)  # nosec B104
