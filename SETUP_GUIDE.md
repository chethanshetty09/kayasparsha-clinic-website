# Kayasprasha Clinic - AI SaaS Tool
## Complete Setup Guide

### Overview
This is a comprehensive AI SaaS application for managing an Ayurvedic clinic. It includes patient registration, medical records, prescription generation, invoice management, and reporting features.

**Tech Stack:**
- Backend: Python (Flask, SQLAlchemy)
- Frontend: React.js
- Database: SQLite
- Notifications: Twilio (SMS/WhatsApp)
- Reports: PDF & Excel export

---

## Prerequisites

1. **Python 3.8+** - Download from [python.org](https://www.python.org/downloads/)
2. **Node.js & npm** - Download from [nodejs.org](https://nodejs.org/)
3. **Git** - Download from [git-scm.com](https://git-scm.com/)

---

## Installation & Setup

### 1. Backend Setup

#### Step 1.1: Create Virtual Environment
```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

#### Step 1.2: Install Dependencies
```bash
pip install -r requirements.txt
```

#### Step 1.3: Configure Environment Variables
Create a `.env` file in the backend directory:

```env
# Flask Configuration
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=your-secret-key-change-in-production

# JWT Configuration
JWT_SECRET=your-jwt-secret-key-change-in-production

# Twilio Configuration (Optional)
TWILIO_ACCOUNT_SID=your_twilio_sid
TWILIO_AUTH_TOKEN=your_twilio_token
TWILIO_PHONE=+1234567890

# Database
DATABASE_URL=sqlite:///kayasprasha_clinic.db
```

**Note:** To get Twilio credentials:
1. Sign up at [twilio.com](https://www.twilio.com/)
2. Get your Account SID and Auth Token from the Dashboard
3. Get a phone number for sending SMS/WhatsApp

#### Step 1.4: Initialize Database
```bash
python app.py
```

This will:
- Create the SQLite database
- Create all tables
- Add default admin user (admin@kayasprasha.com / admin123)
- Add sample services

#### Step 1.5: Run Backend Server
```bash
python app.py
# Server will run on http://localhost:5000
```

---

### 2. Frontend Setup

#### Step 2.1: Create React App
```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install
```

#### Step 2.2: Configure API URL
Update `src/components/api.js` with your backend URL:

```javascript
const API_URL = 'http://localhost:5000/api';
```

#### Step 2.3: Start Frontend Server
```bash
npm start
# Frontend will run on http://localhost:3000
```

---

## File Structure

```
kayasprasha-clinic/
├── backend/
│   ├── app.py                 # Main Flask application
│   ├── models.py              # Database models definition
│   ├── config.py              # Configuration
│   ├── requirements.txt        # Python dependencies
│   ├── pdf_service.py         # PDF generation
│   ├── sms_service.py         # SMS/WhatsApp integration
│   ├── excel_service.py       # Excel export
│   ├── kayasprasha_clinic.db  # SQLite database
│   └── .env                   # Environment variables
│
├── frontend/
│   ├── public/
│   │   └── index.html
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
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── index.js
│   ├── package.json
│   └── .env
│
└── README.md
```

---

## Default Credentials

### Admin User
- **Email:** admin@kayasprasha.com
- **Password:** admin123 (⚠️ Change this in production!)
- **Role:** Admin - Full access to all features

### Creating Additional Users

#### Via API (Using curl or Postman):
```bash
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "doctor@clinic.com",
    "password": "doctor123",
    "name": "Dr. Sharma",
    "phone": "9876543210",
    "role": "doctor"
  }'
```

#### Roles Available:
1. **receptionist** - Can register patients and create invoices
2. **doctor** - Can fill medical forms, create prescriptions
3. **admin** - Full access including service & report management

---

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login user
- `GET /api/auth/verify` - Verify token

### Patients
- `POST /api/patients` - Register patient
- `GET /api/patients` - List all patients
- `GET /api/patients/<patient_id>` - Get patient details
- `PUT /api/patients/<patient_id>` - Update patient

### Medical Records
- `POST /api/medical-records` - Create medical record
- `GET /api/medical-records/<record_id>` - Get record
- `GET /api/medical-records/patient/<patient_id>` - Get patient's records

### Prescriptions
- `POST /api/prescriptions` - Create prescription
- `GET /api/prescriptions/<prescription_id>` - Get prescription

### Invoices
- `POST /api/invoices` - Create invoice
- `GET /api/invoices/<invoice_id>` - Get invoice

### Services (Admin Only)
- `GET /api/services` - List services
- `POST /api/services` - Create service
- `PUT /api/services/<service_id>` - Update service

### Reports (Admin Only)
- `GET /api/reports/export?type=patients` - Export patient report
- `GET /api/reports/export?type=medical_records` - Export medical records
- `GET /api/reports/export?type=invoices` - Export financial report
- `GET /api/reports/export?type=prescriptions` - Export prescriptions

---

## Features & Workflows

### 1. Patient Registration (Receptionist)
1. Navigate to "Register Patient"
2. Fill in patient details (name, phone, age, etc.)
3. System auto-generates unique Patient ID (format: KY-YYYYMMDD-XXXX)
4. Save and use this ID for all future transactions

### 2. Medical Records (Doctor)
1. Navigate to "Medical Form"
2. Enter Patient ID
3. Fill in:
   - Chief Complaint
   - Medical History
   - Family History
   - Current Medications
   - Examination Findings
   - Diagnosis
   - Treatment Notes
4. Save record

### 3. Prescription Generation (Doctor)
1. Fill Medical Form first
2. From the form, generate prescription
3. Add oral medications with dosage, frequency, duration
4. Add Panchakarma therapies if needed
5. Add dietary advice and lifestyle tips
6. Generate PDF prescription
7. Share via SMS/WhatsApp or print

### 4. Invoice Generation (Receptionist/Doctor)
1. Navigate to "Invoices"
2. Select Patient ID
3. Add services (consultation, panchakarma, etc.)
4. System auto-calculates subtotal, tax, and total
5. Mark payment status
6. Generate invoice
7. Print or share via SMS/WhatsApp

### 5. Service Management (Admin Only)
1. Navigate to "Manage Services"
2. Add/Edit services with pricing
3. Available categories:
   - Consultation
   - Panchakarma (Abhyanga, Shirodhara, Basti, etc.)
   - Other

### 6. Reports (Admin Only)
1. Navigate to "Reports"
2. Available reports:
   - Patient Report - List of all patients
   - Medical Records Report - Medical history
   - Financial Report - Invoices and revenue
   - Prescriptions Report - All prescriptions
3. Click to download as Excel file

---

## SMS/WhatsApp Integration (Twilio)

### Setup Twilio
1. Create account at [twilio.com](https://www.twilio.com/)
2. Verify your phone number
3. Get a phone number for sending SMS
4. Add credentials to `.env` file

### Features
- Send prescription notifications
- Send invoice reminders
- Send appointment notifications
- Send follow-up reminders

### Example Message
When a prescription is created, patient receives:
```
🙏 Namaste! 🙏

Your prescription is ready at Kayasprasha Clinic.

📋 Prescription ID: RX-20240115-12345
👨‍⚕️ Doctor: Dr. Sharma

Please visit us to collect your prescription or contact us.

📞 +91-XXXXXXXXXX
🌿 Kayasprasha Clinic
```

---

## PDF Generation

### Prescriptions
- Auto-formatted with clinic branding
- Doctor name and signature space
- Medicines table with dosage
- Panchakarma therapies
- Dietary and lifestyle advice
- Printable format

### Invoices
- Professional invoice format
- Clinic header and details
- Patient information
- Itemized services
- Subtotal, tax, and total
- Payment status
- Printable format

---

## Excel Reports

### Columns Included

**Patient Report:**
- Patient ID, Name, Age, Sex, Phone, City, Blood Group, Registration Date

**Medical Records:**
- Visit Date, Patient ID, Chief Complaint, Diagnosis, Doctor, History, Family History, Follow-up, Created Date

**Financial Report:**
- Invoice ID, Patient ID, Name, Subtotal, Tax, Total, Payment Status, Date
- Summary: Total Invoices, Revenue, Paid Amount, Pending Amount

**Prescriptions:**
- Prescription ID, Patient ID, Doctor, Date, Duration, Status, Notes

---

## Production Deployment

### Security Checklist
- [ ] Change admin password
- [ ] Change JWT_SECRET
- [ ] Change FLASK_SECRET_KEY
- [ ] Set FLASK_ENV=production
- [ ] Set DEBUG=False
- [ ] Add HTTPS/SSL certificates
- [ ] Configure database backups
- [ ] Setup monitoring & logging

### Deployment Options

#### Option 1: Heroku
```bash
# Create Heroku app
heroku create kayasprasha-clinic

# Set environment variables
heroku config:set FLASK_ENV=production
heroku config:set JWT_SECRET=your-secret

# Deploy
git push heroku main
```

#### Option 2: AWS EC2
```bash
# Launch EC2 instance
# Install dependencies
# Run with Gunicorn & Nginx
gunicorn --bind 0.0.0.0:5000 app:app
```

#### Option 3: Docker
```dockerfile
FROM python:3.9
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "app.py"]
```

---

## Troubleshooting

### Database Issues
```bash
# Reset database
rm kayasprasha_clinic.db
python app.py
```

### Frontend Connection Issues
- Ensure backend is running on port 5000
- Check CORS settings in `app.py`
- Clear browser cache

### Twilio SMS Not Working
- Verify credentials in `.env`
- Check phone number format (+91XXXXXXXXXX for India)
- Ensure Twilio account is active

### PDF Generation Issues
- Check ReportLab installation
- Ensure write permissions in `pdfs/` directory

---

## Support & Troubleshooting

For issues:
1. Check console logs (both backend and frontend)
2. Verify all dependencies are installed
3. Ensure ports 5000 and 3000 are available
4. Check database file permissions

---

## License

This project is designed for Kayasprasha Clinic. All rights reserved.

---

## Future Enhancements

- [ ] Video consultation integration
- [ ] Email reminders
- [ ] Appointment scheduling
- [ ] Insurance claim management
- [ ] Patient self-service portal
- [ ] Mobile app (React Native)
- [ ] Multi-clinic support
- [ ] Advanced analytics dashboard

---

## Contact & Support

For technical support or customizations:
- Email: support@kayasprasha.com
- Phone: +91-XXXXXXXXXX

---

**Version:** 1.0.0  
**Last Updated:** January 2024  
**Created with ❤️ for Ayurvedic Healthcare**
