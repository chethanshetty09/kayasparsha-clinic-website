# 🌿 Kayasprasha Clinic - AI SaaS Management System

A comprehensive AI-powered clinic management system designed specifically for Ayurvedic clinics. This full-stack web application streamlines patient management, medical records, prescription generation, and billing operations.

## ✨ Features

### 👥 Patient Management
- **Automated Patient Registration** with unique ID generation (format: KY-YYYYMMDD-XXXX)
- Comprehensive patient profile with medical history
- Contact information and emergency details
- Blood group and allergy tracking
- Follow-up visit management

### 📋 Medical Records
- Complete medical history documentation
- Chief complaint recording
- Medical and family history tracking
- Current medication logging
- Physical examination findings
- Diagnosis and treatment planning
- Follow-up scheduling

### 💊 Prescription Management
- **Auto-generated Prescriptions** from medical forms
- Detailed medication information:
  - Medicine names, forms, dosages
  - Frequency and duration
  - Timing instructions
- Panchakarma therapy specifications
- Dietary and lifestyle advice
- Precaution notes
- **PDF generation** with doctor signature
- Print and share via SMS/WhatsApp

### 💰 Invoice Management
- **Service catalog** with custom pricing:
  - Consultation fees
  - Panchakarma treatments (Abhyanga, Shirodhara, Basti, etc.)
  - Additional services (Snehapana, Swedana, etc.)
- Auto-calculation of taxes
- Payment status tracking
- **PDF invoice generation**
- SMS/WhatsApp sharing
- Print functionality

### 📊 Reporting & Analytics
- **Excel Export Reports**:
  - Patient demographics
  - Medical records analysis
  - Financial/revenue reports
  - Prescription analytics
- Summary statistics
- Revenue tracking (paid, pending, total)
- Flexible filtering and search

### 🔐 Role-Based Access Control
1. **Receptionist**
   - Patient registration
   - View patient basic details (no medical history)
   - Invoice creation and management

2. **Doctor**
   - Full medical records access
   - Prescription generation
   - Medical history viewing
   - Follow-up management

3. **Admin (Super Admin)**
   - All features unlocked
   - Service and pricing management
   - Report generation
   - User management
   - Financial analytics

### 📱 Communication
- **Twilio Integration** for SMS/WhatsApp:
  - Prescription delivery notifications
  - Invoice reminders
  - Appointment notifications
  - Follow-up reminders

### 🔏 Security
- JWT-based authentication
- Password hashing with Werkzeug
- Role-based authorization
- Secure API endpoints
- CORS protection

---

## 🏗️ Architecture

```
┌─────────────────┐         ┌─────────────────┐
│   React.js      │◄────────►│   Flask API     │
│   Frontend      │          │   Backend       │
│   (Port 3000)   │          │   (Port 5000)   │
└─────────────────┘          └────────┬────────┘
                                      │
                    ┌─────────────────┼─────────────────┐
                    │                 │                 │
                ┌───▼──────┐  ┌──────▼──┐  ┌──────▼────┐
                │  SQLite  │  │ Twilio  │  │ ReportLab │
                │ Database │  │   SMS   │  │    PDF    │
                └──────────┘  └─────────┘  └───────────┘
```

### Tech Stack
- **Frontend**: React.js 18, CSS3, JavaScript ES6+
- **Backend**: Python 3.9, Flask, SQLAlchemy ORM
- **Database**: SQLite (local) / PostgreSQL (production ready)
- **Authentication**: JWT (JSON Web Tokens)
- **PDF Generation**: ReportLab
- **Excel Reports**: OpenPyXL, Pandas
- **SMS/WhatsApp**: Twilio API
- **Deployment**: Docker, Heroku, AWS, etc.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Node.js 14+
- npm or yarn

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/kayasprasha/clinic-management.git
cd kayasprasha-clinic
```

2. **Backend Setup**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py  # Initialize database and start server
```

3. **Frontend Setup** (in new terminal)
```bash
cd frontend
npm install
npm start  # Runs on http://localhost:3000
```

4. **Access the Application**
- Frontend: http://localhost:3000
- Backend API: http://localhost:5000/api

### Default Credentials
```
Email: admin@kayasprasha.com
Password: admin123
(⚠️ Change in production)
```

---

## 📚 API Documentation

### Authentication Endpoints
```
POST   /api/auth/register        - Register new user
POST   /api/auth/login           - Login user
GET    /api/auth/verify          - Verify token
```

### Patient Endpoints
```
POST   /api/patients             - Create patient
GET    /api/patients             - List patients
GET    /api/patients/<id>        - Get patient details
PUT    /api/patients/<id>        - Update patient
```

### Medical Records
```
POST   /api/medical-records      - Create medical record
GET    /api/medical-records/<id> - Get medical record
GET    /api/medical-records/patient/<patient_id>
```

### Prescriptions
```
POST   /api/prescriptions        - Create prescription
GET    /api/prescriptions/<id>   - Get prescription
POST   /api/prescriptions/<id>/pdf - Generate PDF
```

### Invoices
```
POST   /api/invoices             - Create invoice
GET    /api/invoices/<id>        - Get invoice
POST   /api/invoices/<id>/pdf    - Generate PDF
```

### Services (Admin)
```
GET    /api/services             - List services
POST   /api/services             - Create service
PUT    /api/services/<id>        - Update service
```

### Reports (Admin)
```
GET    /api/reports/export?type=patients
GET    /api/reports/export?type=medical_records
GET    /api/reports/export?type=invoices
GET    /api/reports/export?type=prescriptions
```

See [SETUP_GUIDE.md](./SETUP_GUIDE.md) for detailed API documentation.

---

## 📖 Usage Guide

### 1. Register Patient
1. Login as Receptionist or Admin
2. Go to "Register Patient"
3. Fill patient details
4. **System auto-generates Patient ID**
5. Save and use for all future references

### 2. Fill Medical Form
1. Login as Doctor
2. Go to "Medical Form"
3. Enter Patient ID
4. Fill medical details
5. Save medical record

### 3. Generate Prescription
1. From medical form, generate prescription
2. Add medications with dosage
3. Add Panchakarma therapies
4. Add dietary advice
5. Generate PDF and share via SMS/WhatsApp

### 4. Create Invoice
1. Go to "Invoices"
2. Select Patient ID
3. Add services from service list
4. Specify quantity
5. Generate invoice
6. Print or share

### 5. View Reports (Admin)
1. Go to "Reports"
2. Select report type
3. Click "Download"
4. Opens as Excel file

---

## 🔧 Configuration

### Environment Variables (.env)
```env
# Flask
FLASK_ENV=development
SECRET_KEY=your-secret-key

# JWT
JWT_SECRET=your-jwt-secret

# Twilio (Optional)
TWILIO_ACCOUNT_SID=your_sid
TWILIO_AUTH_TOKEN=your_token
TWILIO_PHONE=+1234567890

# Database
DATABASE_URL=sqlite:///kayasprasha_clinic.db
```

### Available Panchakarma Services
- Abhyanga (Oil Massage)
- Shirodhara (Oil on Forehead)
- Basti (Enema Therapy)
- Nasya (Nasal Therapy)
- Raktamokshan (Blood Letting)
- Snehapana (Medicated Oil Intake)
- Swedana (Sweating Therapy)
- Pizhichil (Oil Stream Bath)
- Udwarthanam (Herbal Powder Massage)

---

## 📊 Database Schema

### Core Tables
- **users** - User accounts with roles
- **patients** - Patient information
- **medical_records** - Medical history
- **prescriptions** - Generated prescriptions
- **services** - Service catalog with pricing
- **invoices** - Invoice records
- **invoice_items** - Invoice line items

---

## 🔐 Security Features

✅ **Implemented**
- JWT token-based authentication
- Password hashing (bcrypt)
- SQL injection prevention (SQLAlchemy ORM)
- CORS protection
- Role-based access control
- Secure password requirements

✅ **Recommended for Production**
- HTTPS/SSL certificates
- Rate limiting
- Input validation
- CSRF protection
- Security headers
- Database encryption
- Regular backups
- Audit logging

---

## 📱 Twilio SMS/WhatsApp Integration

### Setup
1. Create account at twilio.com
2. Get Account SID and Auth Token
3. Purchase a phone number
4. Add to .env file

### Features
- Prescription delivery notifications
- Invoice reminders
- Appointment confirmations
- Follow-up alerts
- Custom messages

### Example Message
```
🙏 Namaste! 🙏

Your prescription is ready at Kayasprasha Clinic.

📋 Prescription ID: RX-20240115-12345
👨‍⚕️ Doctor: Dr. Sharma

📞 +91-XXXXXXXXXX
🌿 Kayasprasha Clinic
```

---

## 🚀 Deployment

### Heroku
```bash
heroku create kayasprasha
git push heroku main
```

### Docker
```bash
docker build -t kayasprasha .
docker run -p 5000:5000 kayasprasha
```

### AWS EC2
```bash
# See SETUP_GUIDE.md for detailed instructions
```

---

## 🧪 Testing

### Backend Tests
```bash
python -m pytest tests/
```

### Frontend Tests
```bash
npm test
```

---

## 📦 Dependencies

### Backend (Python)
- Flask 2.3.3
- SQLAlchemy 2.0.20
- PyJWT 2.8.0
- ReportLab 4.0.7
- Twilio 8.10.0
- Pandas 2.0.3
- OpenPyXL 3.1.2

### Frontend (Node)
- React 18.2.0
- React DOM 18.2.0
- Axios 1.5.0

---

## 🐛 Troubleshooting

### Backend Issues
```bash
# Reset database
rm kayasprasha_clinic.db
python app.py

# Check port
lsof -i :5000
```

### Frontend Issues
```bash
# Clear cache
npm cache clean --force

# Reinstall dependencies
rm -rf node_modules
npm install
```

### Common Errors
| Error | Solution |
|-------|----------|
| Port already in use | Kill process on port or use different port |
| Database locked | Close all connections, restart server |
| Module not found | Run `pip install -r requirements.txt` |
| CORS errors | Check backend CORS configuration |

---

## 📈 Performance Optimization

- Database indexing on frequently queried fields
- API response caching
- Frontend lazy loading
- PDF generation optimization
- SQL query optimization

---

## 🔄 Future Roadmap

- [ ] Video consultation module
- [ ] Appointment scheduling system
- [ ] Email notifications
- [ ] Insurance claim management
- [ ] Mobile app (React Native)
- [ ] Multi-clinic support
- [ ] Advanced analytics dashboard
- [ ] AI-powered diagnosis suggestions
- [ ] Patient self-service portal
- [ ] Telemedicine features

---

## 📄 License

© 2024 Kayasprasha Clinic. All rights reserved.

---

## 👨‍💼 Support

For technical support, questions, or feature requests:
- Email: support@kayasprasha.com
- Phone: +91-XXXXXXXXXX
- Website: www.kayasprasha.com

---

## 🙏 Acknowledgments

Built with ❤️ for Ayurvedic healthcare practitioners.

---

## 📋 Checklist for First-Time Setup

- [ ] Install Python 3.8+
- [ ] Install Node.js 14+
- [ ] Clone repository
- [ ] Create Python virtual environment
- [ ] Install backend dependencies
- [ ] Create .env file with configuration
- [ ] Run database initialization
- [ ] Start backend server
- [ ] Install frontend dependencies
- [ ] Start frontend server
- [ ] Access http://localhost:3000
- [ ] Login with demo credentials
- [ ] Create a test patient
- [ ] Fill medical form
- [ ] Generate prescription
- [ ] Create invoice
- [ ] Test SMS/WhatsApp (if configured)
- [ ] Generate reports
- [ ] Change admin password (production)

---

**Version:** 1.0.0  
**Last Updated:** January 2024  
**Status:** Production Ready ✅

---

**Made with 🌿 for Ayurvedic Healthcare**
