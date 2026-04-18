"""
Flask Application for Kayasprasha Clinic - AI SaaS Tool
Author: Claude AI
Database: SQLite
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
import os
from datetime import datetime, timedelta
from functools import wraps
import uuid
import json

# Initialize Flask app
app = Flask(__name__)

# Configuration
class Config:
    SQLALCHEMY_DATABASE_URI = 'sqlite:///kayasprasha_clinic.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    JWT_SECRET = os.environ.get('JWT_SECRET', 'jwt-secret-key-change-in-production')
    JWT_ALGORITHM = 'HS256'
    JWT_EXPIRY_HOURS = 24
    TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID', '')
    TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN', '')
    TWILIO_PHONE = os.environ.get('TWILIO_PHONE', '')

app.config.from_object(Config)
CORS(app)
db = SQLAlchemy(app)

# ====================== DATABASE MODELS ======================

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), unique=True, default=lambda: str(uuid.uuid4()))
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
            'medical_record_id': self.medical_record_id,
            'doctor_id': self.doctor_id,
            'prescription_date': self.prescription_date.isoformat(),
            'oral_medications': self.oral_medications,
            'panchakarma_therapies': self.panchakarma_therapies,
            'duration_days': self.duration_days,
            'dietary_advice': self.dietary_advice,
            'lifestyle_advice': self.lifestyle_advice,
            'precautions': self.precautions,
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
        if not payload:
            return jsonify({'message': 'Invalid or expired token'}), 401

        request.user_id = payload['user_id']
        request.user_data = payload['user_data']
        request.user_role = payload['user_data'].get('role')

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


# ====================== API ROUTES ======================

# Authentication Routes
@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register a new user"""
    data = request.get_json()

    if not all(key in data for key in ['email', 'password', 'name', 'phone', 'role']):
        return jsonify({'message': 'Missing required fields'}), 400

    if User.query.filter_by(email=data['email']).first():
        return jsonify({'message': 'Email already exists'}), 400

    user = User(
        email=data['email'],
        name=data['name'],
        phone=data['phone'],
        role=data['role']  # 'receptionist', 'doctor', 'admin'
    )
    user.set_password(data['password'])

    db.session.add(user)
    db.session.commit()

    return jsonify({
        'message': 'User registered successfully',
        'user': user.to_dict()
    }), 201


@app.route('/api/auth/login', methods=['POST'])
def login():
    """Login user"""
    data = request.get_json()

    if not all(key in data for key in ['email', 'password']):
        return jsonify({'message': 'Missing email or password'}), 400

    user = User.query.filter_by(email=data['email']).first()

    if not user or not user.check_password(data['password']):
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


# Patient Routes
@app.route('/api/patients', methods=['POST'])
@token_required
@role_required(['receptionist', 'admin'])
def create_patient():
    """Create a new patient"""
    data = request.get_json()

    if not all(key in data for key in ['name', 'phone']):
        return jsonify({'message': 'Missing required fields'}), 400

    # Generate patient ID
    from datetime import datetime
    import random
    date_str = datetime.now().strftime("%Y%m%d")
    random_suffix = str(random.randint(1000, 9999))
    patient_id = f"KY-{date_str}-{random_suffix}"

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
        created_by=request.user_id
    )

    db.session.add(patient)
    db.session.commit()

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


# Medical Records Routes
@app.route('/api/medical-records', methods=['POST'])
@token_required
@role_required(['doctor', 'admin'])
def create_medical_record():
    """Create a new medical record"""
    data = request.get_json()

    if not all(key in data for key in ['patient_id', 'chief_complaint', 'diagnosis']):
        return jsonify({'message': 'Missing required fields'}), 400

    # Verify patient exists
    patient = Patient.query.get(data['patient_id'])
    if not patient:
        return jsonify({'message': 'Patient not found'}), 404

    record = MedicalRecord(
        patient_id=data['patient_id'],
        doctor_id=request.user_id,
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
@role_required(['doctor', 'admin'])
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

    prescription = Prescription(
        prescription_id=prescription_id,
        patient_id=data['patient_id'],
        medical_record_id=data['medical_record_id'],
        doctor_id=request.user_id,
        oral_medications=data.get('oral_medications'),
        panchakarma_therapies=data.get('panchakarma_therapies'),
        duration_days=data.get('duration_days'),
        dietary_advice=data.get('dietary_advice'),
        lifestyle_advice=data.get('lifestyle_advice'),
        precautions=data.get('precautions')
    )

    db.session.add(prescription)
    db.session.commit()

    return jsonify({
        'message': 'Prescription created successfully',
        'prescription': prescription.to_dict()
    }), 201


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
    """List all active services"""
    services = Service.query.filter_by(is_active=True).all()

    return jsonify({
        'services': [service.to_dict() for service in services],
        'count': len(services)
    }), 200


@app.route('/api/services', methods=['POST'])
@token_required
@role_required(['admin'])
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
    db.session.commit()

    return jsonify({
        'message': 'Service created successfully',
        'service': service.to_dict()
    }), 201


@app.route('/api/services/<int:service_id>', methods=['PUT'])
@token_required
@role_required(['admin'])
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
@app.route('/api/invoices', methods=['POST'])
@token_required
@role_required(['doctor', 'admin'])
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
        doctor_id=request.user_id,
        payment_status=data.get('payment_status', 'pending'),
        payment_method=data.get('payment_method')
    )

    subtotal = 0

    # Add invoice items
    for item_data in data['items']:
        item = InvoiceItem(
            invoice=invoice,
            service_id=item_data.get('service_id'),
            quantity=item_data.get('quantity', 1),
            unit_price=item_data['unit_price'],
            total_price=item_data['quantity'] * item_data['unit_price'] if 'quantity' in item_data else item_data['unit_price'],
            description=item_data.get('description')
        )
        subtotal += item.total_price
        db.session.add(item)

    invoice.subtotal = subtotal
    invoice.tax_amount = subtotal * 0.05  # 5% tax
    invoice.total_amount = subtotal + invoice.tax_amount

    db.session.add(invoice)
    db.session.commit()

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


# Health Check
@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'ok', 'message': 'Kayasprasha Clinic API is running'}), 200


# Error Handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'message': 'Resource not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'message': 'Internal server error'}), 500


# ====================== DATABASE INITIALIZATION ======================

def init_db():
    """Initialize database with tables and sample data"""
    with app.app_context():
        db.create_all()

        # Create default admin user if doesn't exist
        admin = User.query.filter_by(email='admin@kayasprasha.com').first()
        if not admin:
            admin = User(
                email='admin@kayasprasha.com',
                name='Admin User',
                phone='9999999999',
                role='admin'
            )
            admin.set_password('admin123')  # Change this in production!
            db.session.add(admin)

        # Create sample services
        services_data = [
            ('Consultation', 'consultation', 500),
            ('Abhyanga (Oil Massage)', 'panchakarma', 1500),
            ('Shirodhara', 'panchakarma', 2000),
            ('Basti Therapy', 'panchakarma', 3000),
            ('Nasya Therapy', 'panchakarma', 1500),
            ('Snehapana (Medicated Oil Intake)', 'panchakarma', 800),
            ('Swedana (Steam Therapy)', 'panchakarma', 1200),
            ('Pizhichil (Oil Stream Bath)', 'panchakarma', 2500),
        ]

        for service_name, category, price in services_data:
            existing = Service.query.filter_by(service_name=service_name).first()
            if not existing:
                service_id = f"SVC-{service_name[:3].upper()}-{int(price)}"
                service = Service(
                    service_id=service_id,
                    service_name=service_name,
                    category=category,
                    price=price
                )
                db.session.add(service)

        db.session.commit()
        print("Database initialized successfully!")


if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5001)
