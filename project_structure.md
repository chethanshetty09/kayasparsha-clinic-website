# Kayasprasha Clinic - AI SaaS Tool
## Project Structure

```
kayasprasha-clinic/
├── backend/
│   ├── app.py                 # Main Flask app
│   ├── config.py              # Configuration
│   ├── models.py              # Database models
│   ├── routes/
│   │   ├── auth.py           # Authentication endpoints
│   │   ├── patients.py        # Patient endpoints
│   │   ├── medical.py         # Medical records endpoints
│   │   ├── prescriptions.py   # Prescription endpoints
│   │   ├── invoices.py        # Invoice endpoints
│   │   ├── services.py        # Services & pricing endpoints
│   │   └── reports.py         # Report generation
│   ├── services/
│   │   ├── pdf_generator.py   # PDF generation
│   │   ├── sms_service.py     # SMS/WhatsApp via Twilio
│   │   ├── excel_exporter.py  # Excel report export
│   │   └── auth_service.py    # Authentication logic
│   ├── middleware/
│   │   └── auth.py            # JWT authentication middleware
│   ├── utils/
│   │   ├── decorators.py      # Role-based decorators
│   │   └── validators.py      # Data validators
│   ├── database.db            # SQLite database
│   └── requirements.txt       # Python dependencies
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Login.jsx
│   │   │   ├── Dashboard.jsx
│   │   │   ├── PatientRegistration.jsx
│   │   │   ├── MedicalForm.jsx
│   │   │   ├── PrescriptionView.jsx
│   │   │   ├── InvoiceGenerator.jsx
│   │   │   ├── ServiceManagement.jsx
│   │   │   ├── ReportsPage.jsx
│   │   │   └── Navbar.jsx
│   │   ├── services/
│   │   │   └── api.js         # API client
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── index.js
│   ├── package.json
│   └── public/index.html
│
├── .env.example
├── README.md
└── setup_guide.md
```

## Key Features

### 1. Patient Management
- Automatic patient ID generation
- Basic patient details registration
- Medical history tracking
- Follow-up management

### 2. Medical Records
- Main complaint documentation
- Previous medical history
- Family history
- Current medications
- Physical examination findings
- Diagnosis
- Treatment plans (oral meds + panchakarma)

### 3. Prescription Generation
- Auto-generated prescriptions from doctor's input
- Doctor's name and signature
- Printable format (PDF)
- Follow-up prescriptions on revisits

### 4. Invoicing
- Consultation fees
- Panchakarma therapy charges
- Snehapana and other services
- Service management with pricing
- Print & share (SMS/WhatsApp)

### 5. Authentication & Authorization
- Role-based access control:
  - **Receptionist**: Patient registration, basic details only
  - **Doctor**: Full medical history, prescriptions, diagnoses
  - **Super Admin**: All access + service management + reporting

### 6. Reports & Analytics
- Excel export of patient data
- Medical records reports
- Financial reports

### 7. Integrations
- Twilio for SMS/WhatsApp distribution
- PDF generation for prescriptions & invoices
