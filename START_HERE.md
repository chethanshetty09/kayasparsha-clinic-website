# 🌿 Kayasprasha Clinic - START HERE

## ⚡ Quick Start (5 Minutes)

### **Terminal 1: Start Backend**

```bash
# Navigate to backend folder
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Run the backend
python app.py
```

**Expected Output:**
```
✓ Database initialized successfully!
 * Running on http://localhost:5000
```

---

### **Terminal 2: Start Frontend**

```bash
# Navigate to frontend folder
cd frontend

# Install dependencies
npm install

# Start the application
npm start
```

**Expected Output:**
```
Compiled successfully!
You can now view kayasprasha-clinic in the browser.
Local: http://localhost:3000
```

---

## 🔐 Login Credentials

Once both servers are running:

1. Open: **http://localhost:3000**
2. Login with:
   - **Email:** admin@kayasprasha.com
   - **Password:** admin123

---

## 📁 Project Structure

```
kayasprasha-clinic/
│
├── backend/
│   ├── app.py                    # Main Flask application
│   ├── app_additional_routes.py  # Extra API routes
│   ├── config.py                 # Configuration
│   ├── backend_models.py         # Database schema
│   ├── pdf_service.py            # PDF generation
│   ├── sms_service.py            # SMS/WhatsApp
│   ├── excel_service.py          # Excel reports
│   ├── requirements.txt          # Python packages
│   ├── .env.example              # Environment template
│   └── kayasprasha_clinic.db     # SQLite database (auto-created)
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx               # Main React component
│   │   ├── App.css               # Styling
│   │   ├── index.js              # Entry point
│   │   ├── components/
│   │   │   └── index.jsx         # All UI components
│   │   └── services/
│   │       └── api.js            # API client
│   ├── public/
│   │   └── index.html            # HTML template
│   ├── package.json              # NPM packages
│   └── node_modules/             # Dependencies (auto-created)
│
├── README.md                      # Project overview
├── SETUP_GUIDE.md                # Detailed setup
├── INDEX.md                       # File index
├── IMPLEMENTATION_SUMMARY.md     # Complete details
├── .gitignore                     # Git ignore file
└── START_HERE.md                  # This file
```

---

## ✨ What You Can Do Now

### 👥 Patient Management
1. **Register Patient** → Auto-generates ID (KY-YYYYMMDD-XXXX)
2. **View Patient Details** → See all patient information
3. **Track Medical History** → Complete medical records

### 💊 Medical & Prescriptions
1. **Fill Medical Form** → Document patient complaints & history
2. **Create Prescription** → Auto-generate from medical form
3. **Download PDF** → Print prescriptions
4. **Share via SMS/WhatsApp** → Twilio integration (if configured)

### 💰 Invoicing
1. **Create Invoice** → Select services & quantities
2. **Auto-calculate** → Tax and total computed automatically
3. **Print Invoice** → Professional PDF format
4. **Track Payments** → Mark paid/pending status

### 📊 Reports (Admin Only)
1. **Patient Report** → Export all patient data
2. **Medical Records** → Medical history export
3. **Financial Report** → Revenue & payments
4. **Prescriptions Report** → All prescriptions

---

## 🔧 First Time Setup Troubleshooting

### Issue: "Port 5000 already in use"
```bash
# Find and kill process on port 5000
# macOS/Linux:
lsof -i :5000
kill -9 <PID>

# Windows:
netstat -ano | findstr :5000
taskkill /PID <PID> /F
```

### Issue: "pip: command not found"
```bash
# Install Python from python.org
# Verify installation:
python --version
```

### Issue: "npm: command not found"
```bash
# Install Node.js from nodejs.org
# Verify installation:
node --version
npm --version
```

### Issue: "ModuleNotFoundError"
```bash
# Ensure you're in backend folder
cd backend

# Ensure venv is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Issue: "CORS error" or "API not connecting"
1. Make sure backend is running on `http://localhost:5000`
2. Check browser console for error messages
3. Verify `.env` file exists in backend folder

---

## 📚 Next Steps

1. **Read Documentation:**
   - [README.md](./README.md) - Features & overview
   - [SETUP_GUIDE.md](./SETUP_GUIDE.md) - Detailed setup
   - [INDEX.md](./INDEX.md) - File reference

2. **Test the Application:**
   - Create a test patient
   - Fill a medical form
   - Generate a prescription
   - Create an invoice
   - Export reports

3. **Customize:**
   - Change admin password (IMPORTANT!)
   - Update clinic information
   - Add your services & pricing
   - Create user accounts for staff

4. **Deploy:**
   - When ready for production, follow SETUP_GUIDE.md → "Production Deployment"

---

## 🆘 Need Help?

### Documentation
- [README.md](./README.md) - Overview
- [SETUP_GUIDE.md](./SETUP_GUIDE.md) - Setup help
- [INDEX.md](./INDEX.md) - File reference
- [IMPLEMENTATION_SUMMARY.md](./IMPLEMENTATION_SUMMARY.md) - Details

### Common Commands

**Backend:**
```bash
cd backend
source venv/bin/activate    # Activate venv
pip install -r requirements.txt  # Install packages
python app.py               # Run server
```

**Frontend:**
```bash
cd frontend
npm install                 # Install packages
npm start                   # Run development server
npm build                   # Build for production
```

### Check if Servers are Running
- Backend: http://localhost:5000/api/health
- Frontend: http://localhost:3000

---

## 🎯 Key Files to Know

| File | Purpose |
|------|---------|
| `backend/app.py` | Backend server - handles all API requests |
| `backend/requirements.txt` | Python packages needed |
| `frontend/src/App.jsx` | Main React component |
| `frontend/package.json` | NPM packages needed |
| `backend/.env` | Configuration (create from .env.example) |

---

## ⚠️ Important!

**BEFORE PRODUCTION:**
1. ⚠️ Change admin password from `admin123`
2. ⚠️ Update `.env` file with your settings
3. ⚠️ Configure Twilio (if using SMS)
4. ⚠️ Setup HTTPS/SSL
5. ⚠️ Enable regular backups

---

## 🎉 You're Ready!

Everything is set up. Just:
1. Start backend (`cd backend && python app.py`)
2. Start frontend (`cd frontend && npm start`)
3. Login at http://localhost:3000

**Happy healing! 🌿**

---

**Questions?** See [README.md](./README.md) or [SETUP_GUIDE.md](./SETUP_GUIDE.md)

**Version:** 1.0.0 | **Status:** Ready to Use ✅
