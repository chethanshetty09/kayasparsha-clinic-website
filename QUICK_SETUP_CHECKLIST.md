# ✅ Kayasprasha Clinic - Quick Setup Checklist

## 📋 Pre-Setup Requirements

- [ ] Python 3.8+ installed (`python --version`)
- [ ] Node.js & npm installed (`node --version` & `npm --version`)
- [ ] Text editor or IDE (VS Code recommended)
- [ ] Git installed (optional, for version control)

---

## 🚀 Step-by-Step Setup

### **Step 1: Backend Setup (3-5 minutes)**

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

# Install Python packages
pip install -r requirements.txt

# Create .env file from template
cp .env.example .env

# Run backend server
python app.py
```

**Expected Output:**
```
✓ Database initialized successfully!
 * Running on http://localhost:5000
 * Press CTRL+C to quit
```

✅ **Backend Ready!** Keep this terminal open.

---

### **Step 2: Frontend Setup (2-3 minutes)**

Open a NEW terminal window and run:

```bash
# Navigate to frontend folder
cd frontend

# Install npm packages
npm install

# Start development server
npm start
```

**Expected Output:**
```
Compiled successfully!

You can now view kayasprasha-clinic in the browser.

  Local:            http://localhost:3000
  On Your Network:  http://192.168.x.x:3000
```

✅ **Frontend Ready!** Browser should open automatically.

---

### **Step 3: First Login**

1. Open your browser: **http://localhost:3000**
2. Login with:
   - **Email:** admin@kayasprasha.com
   - **Password:** admin123

3. You should see the **Dashboard**

✅ **Application is Running!**

---

## 🎯 Verify Everything Works

### Test Backend API
```bash
curl http://localhost:5000/api/health
```
Expected: `{"status": "ok", "message": "Kayasprasha Clinic API is running"}`

### Test Frontend
- Open http://localhost:3000
- You should see the Kayasprasha Clinic login page

### Test Features
- [ ] Can login
- [ ] Can register a patient
- [ ] Can view patient list
- [ ] Can fill medical form
- [ ] Can create invoice

---

## 🔧 Troubleshooting

### ❌ "Port 5000 already in use"
**Solution:** Kill the process on port 5000
```bash
# macOS/Linux:
lsof -i :5000 | grep LISTEN | awk '{print $2}' | xargs kill -9

# Windows:
netstat -ano | findstr :5000
taskkill /PID <PID> /F
```

### ❌ "ModuleNotFoundError: No module named 'flask'"
**Solution:** Ensure you're in the backend folder with venv activated
```bash
cd backend
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

### ❌ "npm: command not found"
**Solution:** Install Node.js from https://nodejs.org/

### ❌ "CORS error" or "Cannot GET /api/..."
**Solution:** 
1. Make sure backend is running on `http://localhost:5000`
2. Check that you didn't close the backend terminal
3. Check browser console for detailed error

### ❌ "Cannot find module 'react-scripts'"
**Solution:**
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
```

---

## 📁 Project Structure Reference

```
kayasprasha-clinic/
├── backend/
│   ├── app.py                  ← Main backend
│   ├── config.py               ← Configuration
│   ├── pdf_service.py          ← PDF generation
│   ├── sms_service.py          ← SMS/WhatsApp
│   ├── excel_service.py        ← Excel reports
│   ├── requirements.txt        ← Python packages
│   ├── .env.example           ← Copy to .env
│   └── kayasprasha_clinic.db  ← SQLite (auto-created)
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx            ← Main component
│   │   ├── App.css            ← Styling
│   │   ├── components/        ← UI components
│   │   └── services/          ← API client
│   ├── public/
│   │   └── index.html        ← HTML template
│   └── package.json          ← NPM config
│
├── START_HERE.md             ← Quick start guide
├── README.md                 ← Project overview
├── SETUP_GUIDE.md            ← Detailed setup
└── FOLDER_STRUCTURE.txt      ← Folder reference
```

---

## 🔑 Important Files to Know

| File | Purpose | When to Edit |
|------|---------|--------------|
| `backend/.env` | Configuration | Setup, before production |
| `backend/app.py` | Main backend logic | Add features |
| `frontend/src/App.jsx` | Main React component | Customize UI |
| `backend/requirements.txt` | Python packages | Add dependencies |
| `frontend/package.json` | NPM packages | Add dependencies |

---

## ⚙️ Configuration (.env)

The `.env` file in `backend/` needs to be created:

```bash
# In backend folder:
cp .env.example .env
```

Then edit `.env` with your settings:

```env
FLASK_ENV=development
SECRET_KEY=your-secret-key
JWT_SECRET=your-jwt-secret
TWILIO_ACCOUNT_SID=your-twilio-sid  (optional)
TWILIO_AUTH_TOKEN=your-twilio-token  (optional)
TWILIO_PHONE=+1234567890            (optional)
```

---

## 🚀 First Actions After Setup

1. **Login** with admin@kayasprasha.com / admin123
2. **Register a Patient**
   - Click "Register Patient"
   - Fill in patient details
   - System generates Patient ID
3. **Create Medical Record**
   - Click "Medical Form"
   - Enter Patient ID
   - Fill in medical information
4. **Generate Prescription**
   - Click "Prescriptions"
   - Add medications & therapies
   - Download PDF
5. **Create Invoice**
   - Click "Invoices"
   - Select services
   - Generate invoice

---

## 📚 Documentation Guide

| Document | Read When | Time |
|----------|-----------|------|
| **START_HERE.md** | First time setup | 5 min |
| **README.md** | Want overview | 10 min |
| **SETUP_GUIDE.md** | Detailed help needed | 30 min |
| **INDEX.md** | Need file reference | 5 min |
| **FOLDER_STRUCTURE.txt** | Want to understand structure | 5 min |

---

## ⚠️ Important Before Production

- [ ] Change admin password from `admin123`
- [ ] Update `.env` with production values
- [ ] Configure Twilio (if using SMS)
- [ ] Enable HTTPS/SSL
- [ ] Setup database backups
- [ ] Update clinic information
- [ ] Test all features thoroughly

---

## 🆘 Quick Troubleshooting

**Nothing opening?**
- Backend running? Check `http://localhost:5000/api/health`
- Frontend running? Check `http://localhost:3000`
- Both terminals open?

**Getting errors?**
- Check terminal output for error messages
- Check browser console (F12) for errors
- Ensure all dependencies installed

**Still stuck?**
1. Read [SETUP_GUIDE.md](./SETUP_GUIDE.md) → Troubleshooting section
2. Check [README.md](./README.md) → API Documentation
3. Review [FOLDER_STRUCTURE.txt](./FOLDER_STRUCTURE.txt)

---

## ✅ Success Checklist

When everything is working:

- [ ] Backend running on http://localhost:5000
- [ ] Frontend running on http://localhost:3000
- [ ] Can login with admin@kayasprasha.com
- [ ] Can register a patient
- [ ] Can create medical record
- [ ] Can generate prescription (PDF)
- [ ] Can create invoice (PDF)
- [ ] Can export reports (Excel)

---

## 📞 Support

### Questions About:
- **Setup** → Read [START_HERE.md](./START_HERE.md)
- **Installation** → Read [SETUP_GUIDE.md](./SETUP_GUIDE.md)
- **Features** → Read [README.md](./README.md)
- **Files** → Read [FOLDER_STRUCTURE.txt](./FOLDER_STRUCTURE.txt)
- **Details** → Read [IMPLEMENTATION_SUMMARY.md](./IMPLEMENTATION_SUMMARY.md)

---

## 🎉 Next Steps

1. ✅ Complete this checklist
2. ✅ Verify everything works
3. ✅ Create test patient & records
4. ✅ Explore all features
5. ⏭️ Read deployment guide (when ready)
6. ⏭️ Deploy to production

---

## 📌 Commands Reference

**Backend:**
```bash
cd backend
source venv/bin/activate    # Activate (macOS/Linux)
venv\Scripts\activate       # Activate (Windows)
python app.py              # Run server
deactivate                 # Deactivate venv
```

**Frontend:**
```bash
cd frontend
npm install                # Install packages (first time)
npm start                  # Start dev server
npm build                  # Build for production
npm test                   # Run tests
```

---

**Version:** 1.0.0  
**Status:** ✅ Ready to Use  
**Created:** January 2024  

**Happy healing! 🌿**
