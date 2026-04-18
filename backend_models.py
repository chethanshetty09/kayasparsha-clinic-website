"""
Database Models for Kayasprasha Clinic SaaS
Using SQLAlchemy ORM with SQLite
"""

from datetime import datetime
from enum import Enum
import uuid

class UserRole(str, Enum):
    RECEPTIONIST = "receptionist"
    DOCTOR = "doctor"
    ADMIN = "admin"


class MedicationForm(str, Enum):
    TABLET = "tablet"
    CAPSULE = "capsule"
    POWDER = "powder"
    LIQUID = "liquid"
    OIL = "oil"
    GHEE = "ghee"


class PanchakarmaType(str, Enum):
    ABHYANGA = "abhyanga"  # Oil massage
    SHIRODHARA = "shirodhara"  # Oil on forehead
    BASTI = "basti"  # Enema therapy
    NASYA = "nasya"  # Nasal therapy
    RAKTAMOKSHAN = "raktamokshan"  # Blood letting
    SNEHAPANA = "snehapana"  # Medicated oil intake
    SWEDANA = "swedana"  # Sweating therapy
    PIZHICHIL = "pizhichil"  # Oil stream bath
    UDWARTHANAM = "udwarthanam"  # Herbal powder massage


"""
SQLAlchemy Models Definition
Tables:
1. Users - for authentication
2. Patients - patient information
3. MedicalRecords - complete medical history
4. Prescriptions - generated prescriptions
5. PrescriptionMedications - medications in prescription
6. PanchakarmaTherapies - panchakarma treatments
7. Services - services offered with pricing
8. Invoices - patient invoices
9. InvoiceItems - individual items in invoice
"""

# Model definitions (Python data classes structure)
MODELS_SCHEMA = {
    "users": {
        "id": "Integer, Primary Key",
        "user_id": "String, Unique (UUID)",
        "email": "String, Unique, Required",
        "phone": "String, Required",
        "password_hash": "String, Required (hashed)",
        "name": "String, Required",
        "role": "Enum(receptionist, doctor, admin), Required",
        "clinic_name": "String (Kayasprasha)",
        "is_active": "Boolean, Default True",
        "created_at": "DateTime, Default now",
        "updated_at": "DateTime, Default now"
    },

    "patients": {
        "id": "Integer, Primary Key",
        "patient_id": "String, Unique (Auto-generated)",
        "name": "String, Required",
        "sex": "Enum(male, female, other)",
        "age": "Integer",
        "phone": "String, Required",
        "email": "String",
        "address": "Text",
        "city": "String",
        "state": "String",
        "pincode": "String",
        "emergency_contact": "String",
        "blood_group": "String",
        "allergies": "Text",
        "registration_date": "DateTime, Default now",
        "created_by": "ForeignKey(users.id) - Receptionist who registered",
        "created_at": "DateTime",
        "updated_at": "DateTime"
    },

    "medical_records": {
        "id": "Integer, Primary Key",
        "patient_id": "ForeignKey(patients.id)",
        "visit_date": "DateTime, Default now",
        "doctor_id": "ForeignKey(users.id)",
        "chief_complaint": "Text, Required",
        "previous_medical_history": "Text",
        "family_history": "Text",
        "current_medications": "Text",
        "examination_findings": "Text",
        "diagnosis": "Text, Required",
        "treatment_notes": "Text",
        "follow_up_date": "DateTime",
        "is_follow_up": "Boolean, Default False",
        "previous_record_id": "ForeignKey(medical_records.id) - For follow-ups",
        "created_at": "DateTime"
    },

    "prescriptions": {
        "id": "Integer, Primary Key",
        "prescription_id": "String, Unique (Auto-generated)",
        "patient_id": "ForeignKey(patients.id)",
        "medical_record_id": "ForeignKey(medical_records.id)",
        "doctor_id": "ForeignKey(users.id)",
        "prescription_date": "DateTime, Default now",
        "oral_medications": "JSON - Array of medications",
        "panchakarma_therapies": "JSON - Array of therapies",
        "duration_days": "Integer",
        "dietary_advice": "Text",
        "lifestyle_advice": "Text",
        "precautions": "Text",
        "pdf_generated": "Boolean",
        "is_printed": "Boolean",
        "created_at": "DateTime"
    },

    "prescription_medications": {
        "id": "Integer, Primary Key",
        "prescription_id": "ForeignKey(prescriptions.id)",
        "medication_name": "String, Required",
        "form": "Enum(tablet, capsule, powder, etc)",
        "dosage": "String (e.g., '2 tablets')",
        "frequency": "String (e.g., 'twice daily')",
        "duration": "String (e.g., '7 days')",
        "timing": "String (e.g., 'after food')",
        "notes": "Text"
    },

    "panchakarma_sessions": {
        "id": "Integer, Primary Key",
        "prescription_id": "ForeignKey(prescriptions.id)",
        "therapy_type": "Enum(abhyanga, shirodhara, etc)",
        "duration_days": "Integer",
        "sessions_per_week": "Integer",
        "notes": "Text"
    },

    "services": {
        "id": "Integer, Primary Key",
        "service_id": "String, Unique",
        "service_name": "String, Required (e.g., Consultation, Abhyanga, etc)",
        "category": "Enum(consultation, panchakarma, other)",
        "price": "Decimal, Required",
        "description": "Text",
        "is_active": "Boolean, Default True",
        "created_at": "DateTime",
        "updated_at": "DateTime"
    },

    "invoices": {
        "id": "Integer, Primary Key",
        "invoice_id": "String, Unique (Auto-generated)",
        "patient_id": "ForeignKey(patients.id)",
        "visit_date": "DateTime",
        "doctor_id": "ForeignKey(users.id)",
        "subtotal": "Decimal",
        "tax_amount": "Decimal (if applicable)",
        "total_amount": "Decimal",
        "payment_status": "Enum(paid, pending, partial)",
        "payment_method": "String (cash, card, etc)",
        "issued_date": "DateTime",
        "due_date": "DateTime",
        "notes": "Text",
        "is_printed": "Boolean",
        "is_sms_sent": "Boolean",
        "created_at": "DateTime"
    },

    "invoice_items": {
        "id": "Integer, Primary Key",
        "invoice_id": "ForeignKey(invoices.id)",
        "service_id": "ForeignKey(services.id)",
        "quantity": "Integer",
        "unit_price": "Decimal",
        "total_price": "Decimal",
        "description": "Text"
    }
}


# Patient ID Generation
def generate_patient_id():
    """Generate unique patient ID in format: KY-YYYYMMDD-XXXX"""
    from datetime import datetime
    import random
    date_str = datetime.now().strftime("%Y%m%d")
    random_suffix = str(random.randint(1000, 9999))
    return f"KY-{date_str}-{random_suffix}"


def generate_prescription_id():
    """Generate unique prescription ID in format: RX-YYYYMMDD-XXXX"""
    from datetime import datetime
    import random
    date_str = datetime.now().strftime("%Y%m%d")
    random_suffix = str(random.randint(10000, 99999))
    return f"RX-{date_str}-{random_suffix}"


def generate_invoice_id():
    """Generate unique invoice ID in format: INV-YYYYMMDD-XXXX"""
    from datetime import datetime
    import random
    date_str = datetime.now().strftime("%Y%m%d")
    random_suffix = str(random.randint(10000, 99999))
    return f"INV-{date_str}-{random_suffix}"
