# 🚀 Complete End-to-End Deployment Guide

## Overview

This guide covers:
1. **Local Development** - Get it running on your machine
2. **Testing** - Verify all features work
3. **Production Deployment** - Deploy to cloud

---

# PART 1: LOCAL DEVELOPMENT SETUP

## Prerequisites Check

```bash
# Check Python
python --version          # Should be 3.8+

# Check Node.js
node --version           # Should be 14+
npm --version            # Should be 6+
```

If any are missing, install from:
- Python: https://python.org
- Node.js: https://nodejs.org

---

## Step 1: Backend Setup

### 1.1 Navigate to Backend
```bash
cd backend
```

### 1.2 Create Virtual Environment
```bash
# macOS/Linux:
python3 -m venv venv
source venv/bin/activate

# Windows:
python -m venv venv
venv\Scripts\activate
```

### 1.3 Install Dependencies
```bash
pip install -r requirements.txt
```

### 1.4 Create .env File
```bash
# Copy the example
cp .env.example .env

# Edit .env with your settings (nano, vim, or your editor)
nano .env
```

**Edit these values in .env:**
```env
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=your-secret-key-here-change-in-production
JWT_SECRET=your-jwt-secret-here-change-in-production
DATABASE_URL=sqlite:///kayasprasha_clinic.db
TWILIO_ACCOUNT_SID=           # Optional - for SMS
TWILIO_AUTH_TOKEN=            # Optional - for SMS
TWILIO_PHONE=+1234567890      # Optional - for SMS
```

### 1.5 Start Backend Server
```bash
python app.py
```

**Expected Output:**
```
✓ Database initialized successfully!
 * Running on http://localhost:5000
 * Press CTRL+C to quit
```

✅ **Backend is running!** Keep this terminal open.

---

## Step 2: Frontend Setup

### 2.1 Open New Terminal (Keep Backend Running)

```bash
cd frontend
```

### 2.2 Install Dependencies
```bash
npm install
```

### 2.3 Start Development Server
```bash
npm start
```

**Expected Output:**
```
Compiled successfully!

You can now view kayasprasha-clinic in the browser.

  Local:            http://localhost:3000
  On Your Network:  http://192.168.x.x:3000
```

✅ **Frontend is running!**

---

## Step 3: First Login & Test

### 3.1 Open Browser
Navigate to: **http://localhost:3000**

You should see the Kayasprasha Clinic login page.

### 3.2 Login with Admin Account
```
Email:    admin@kayasprasha.com
Password: admin123
```

### 3.3 Test Key Features

**✅ Test Patient Registration:**
- Click "Register Patient"
- Fill in patient details
- Click "Register Patient"
- Verify Patient ID is generated (format: KY-YYYYMMDD-XXXX)

**✅ Test Medical Form:**
- Click "Medical Form"
- Enter Patient ID
- Fill in medical details
- Save

**✅ Test Invoice:**
- Click "Invoices"
- Select Patient ID
- Add services
- Verify subtotal, tax, total auto-calculate
- Create invoice

**✅ Test Reports (Admin):**
- Click "Reports"
- Try downloading different reports
- Verify Excel files download

---

# PART 2: VERIFICATION CHECKLIST

## Backend Verification

```bash
# Terminal 1 (Backend running)
# Test API endpoints

# In a new terminal:
curl http://localhost:5000/api/health
# Expected: {"status":"ok","message":"Kayasprasha Clinic API is running"}

curl http://localhost:5000/api/services
# Expected: JSON list of services
```

## Frontend Verification

- [ ] Can access http://localhost:3000
- [ ] Login page loads
- [ ] Can login with admin credentials
- [ ] Dashboard displays
- [ ] Can register patient
- [ ] Can fill medical form
- [ ] Can create invoice
- [ ] Can generate reports
- [ ] No errors in browser console (F12)

---

# PART 3: PRODUCTION DEPLOYMENT

## Pre-Production Checklist

- [ ] Change admin password
- [ ] Update JWT_SECRET in .env
- [ ] Update SECRET_KEY in .env
- [ ] Configure database (PostgreSQL recommended)
- [ ] Setup backups
- [ ] Setup monitoring
- [ ] Test all features thoroughly

---

## Option 1: Deploy to Heroku (Easiest)

### 1.1 Install Heroku CLI
```bash
# From https://devcenter.heroku.com/articles/heroku-cli
brew tap heroku/brew && brew install heroku  # macOS
# or
npm install -g heroku  # All platforms
```

### 1.2 Login to Heroku
```bash
heroku login
```

### 1.3 Create Heroku Apps

**Backend:**
```bash
cd backend
heroku create kayasprasha-clinic-api
```

**Frontend:**
```bash
cd frontend
heroku create kayasprasha-clinic-web
```

### 1.4 Configure Environment Variables

**For Backend:**
```bash
heroku config:set -a kayasprasha-clinic-api FLASK_ENV=production
heroku config:set -a kayasprasha-clinic-api SECRET_KEY=your-production-secret
heroku config:set -a kayasprasha-clinic-api JWT_SECRET=your-production-jwt-secret
```

### 1.5 Deploy Backend
```bash
cd backend
git init
git add .
git commit -m "Initial commit"
git push heroku main
```

### 1.6 Deploy Frontend
```bash
cd frontend
# Update API_URL to point to your Heroku backend
# Edit: src/services/api.js
# Change: const API_URL = 'https://kayasprasha-clinic-api.herokuapp.com/api';

npm run build
# Deploy to Heroku
git init
git add .
git commit -m "Initial commit"
git push heroku main
```

### 1.7 Verify
```bash
heroku open -a kayasprasha-clinic-web
```

---

## Option 2: Deploy to AWS EC2

### 2.1 Launch EC2 Instance

1. Go to AWS Console
2. Launch Ubuntu 20.04 instance
3. Create security group allowing:
   - Port 22 (SSH)
   - Port 80 (HTTP)
   - Port 443 (HTTPS)
   - Port 3000 (Frontend dev)
   - Port 5000 (Backend)

### 2.2 SSH into Instance
```bash
ssh -i your-key.pem ubuntu@your-instance-ip
```

### 2.3 Install Dependencies
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python
sudo apt install python3-pip python3-venv -y

# Install Node.js
curl -fsSL https://deb.nodesource.com/setup_16.x | sudo -E bash -
sudo apt install nodejs -y

# Install Nginx (reverse proxy)
sudo apt install nginx -y

# Install Supervisor (process manager)
sudo apt install supervisor -y
```

### 2.4 Clone Project
```bash
cd /var/www
git clone <your-repo-url> kayasprasha-clinic
cd kayasprasha-clinic
```

### 2.5 Setup Backend

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env for production
cp .env.example .env
nano .env  # Update with production values
```

### 2.6 Setup Frontend

```bash
cd ../frontend

# Install and build
npm install
npm run build

# Copy build to Nginx
sudo cp -r build /var/www/kayasprasha-clinic/
sudo chown -R www-data:www-data /var/www/kayasprasha-clinic/
```

### 2.7 Configure Nginx

**File:** `/etc/nginx/sites-available/kayasprasha`

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # Frontend
    location / {
        root /var/www/kayasprasha-clinic/build;
        try_files $uri /index.html;
    }

    # Backend API
    location /api/ {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

Enable it:
```bash
sudo ln -s /etc/nginx/sites-available/kayasprasha /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 2.8 Setup Supervisor for Backend

**File:** `/etc/supervisor/conf.d/kayasprasha.conf`

```ini
[program:kayasprasha]
directory=/var/www/kayasprasha-clinic/backend
command=/var/www/kayasprasha-clinic/backend/venv/bin/python app.py
autostart=true
autorestart=true
user=www-data
redirect_stderr=true
stdout_logfile=/var/log/kayasprasha.log
```

Enable it:
```bash
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start kayasprasha
```

### 2.9 Setup SSL with Let's Encrypt

```bash
sudo apt install certbot python3-certbot-nginx -y
sudo certbot --nginx -d your-domain.com
```

### 2.10 Verify
```bash
# Check backend
curl http://localhost:5000/api/health

# Check frontend at your domain
# https://your-domain.com
```

---

## Option 3: Deploy with Docker

### 3.1 Create Backend Dockerfile

**File:** `backend/Dockerfile`

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "app.py"]
```

### 3.2 Create Frontend Dockerfile

**File:** `frontend/Dockerfile`

```dockerfile
FROM node:16 as build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm install

COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/build /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

### 3.3 Create docker-compose.yml

**File:** `docker-compose.yml`

```yaml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "5000:5000"
    environment:
      - FLASK_ENV=production
      - SECRET_KEY=${SECRET_KEY}
      - JWT_SECRET=${JWT_SECRET}
    volumes:
      - ./backend:/app

  frontend:
    build: ./frontend
    ports:
      - "3000:80"
    depends_on:
      - backend
```

### 3.4 Build and Run

```bash
docker-compose up -d
```

Access at: `http://localhost:3000`

---

# PART 4: POST-DEPLOYMENT

## Monitoring

### Logs
```bash
# Backend logs
tail -f /var/log/kayasprasha.log

# Frontend logs
docker logs kayasprasha-clinic-web
```

### Health Checks
```bash
# Check backend
curl https://your-domain.com/api/health

# Check frontend
curl https://your-domain.com
```

## Backups

**Setup daily backups:**
```bash
# Backup database
sqlite3 kayasprasha_clinic.db ".backup '/backups/$(date +%Y%m%d).db'"

# Or for PostgreSQL
pg_dump kayasprasha > /backups/$(date +%Y%m%d).sql
```

## Updates

When you deploy updates:

```bash
# Backend
cd backend
git pull
pip install -r requirements.txt
supervisorctl restart kayasprasha

# Frontend
cd frontend
git pull
npm install
npm run build
```

---

# PART 5: TROUBLESHOOTING

## Common Issues

### Backend Won't Start
```bash
# Check if port 5000 is in use
lsof -i :5000

# Check database
sqlite3 backend/kayasprasha_clinic.db ".tables"

# Check logs
tail -f backend/nohup.out
```

### Frontend Can't Connect to API
```bash
# Check API URL in frontend/src/services/api.js
# Update if deploying to different server

# Check CORS settings in backend/app.py
# Make sure frontend domain is allowed
```

### Database Issues
```bash
# Reset database
rm backend/kayasprasha_clinic.db
python backend/app.py  # Reinitialize
```

---

# DEPLOYMENT SUMMARY

| Component | Local | Heroku | AWS EC2 | Docker |
|-----------|-------|--------|---------|--------|
| Setup Time | 10 min | 15 min | 30 min | 20 min |
| Cost | Free | Free tier | $5-20/mo | Free (self-hosted) |
| Complexity | Easy | Easy | Medium | Medium |
| Scaling | N/A | Automatic | Manual | Automatic |

---

## Recommended for You

**Development:** Local setup + testing
**Production:** Heroku (easiest) or AWS (more control)

---

## Next Steps

1. Complete local setup (Part 1)
2. Run verification checklist (Part 2)
3. Choose deployment option (Part 3)
4. Deploy and monitor (Part 4)
5. Setup backups immediately

---

**Need help with any step? Let me know!** 🌿
