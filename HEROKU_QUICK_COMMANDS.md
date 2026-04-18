# ⚡ Heroku Quick Commands (Copy & Paste)

## Installation

```bash
# Install Heroku CLI
brew tap heroku/brew && brew install heroku  # macOS

# Verify
heroku --version

# Login
heroku login
```

---

## Backend Deployment

```bash
# Navigate to backend
cd backend

# Create Heroku app for backend
heroku create kayasprasha-clinic-api

# Set environment variables
heroku config:set -a kayasprasha-clinic-api FLASK_ENV=production
heroku config:set -a kayasprasha-clinic-api SECRET_KEY=$(openssl rand -hex 32)
heroku config:set -a kayasprasha-clinic-api JWT_SECRET=$(openssl rand -hex 32)

# Create Procfile
echo "web: python app.py" > Procfile

# Initialize git (if not already done)
git init
git add .
git commit -m "Deploy Kayasprasha Backend"

# Deploy
git push heroku main

# View logs
heroku logs --tail -a kayasprasha-clinic-api

# Test backend API
curl https://kayasprasha-clinic-api.herokuapp.com/api/health
```

---

## Frontend Deployment

```bash
# Navigate to frontend
cd ../frontend

# Create Heroku app for frontend
heroku create kayasprasha-clinic-web

# Update API URL in src/services/api.js
# Change: const API_URL = 'http://localhost:5000/api';
# To: const API_URL = 'https://kayasprasha-clinic-api.herokuapp.com/api';

# Build
npm run build

# Create Procfile
echo "web: npx serve -s build -l 3000" > Procfile

# Initialize git (if not already done)
git init
git add .
git commit -m "Deploy Kayasprasha Frontend"

# Deploy
git push heroku main

# View logs
heroku logs --tail -a kayasprasha-clinic-web

# Open in browser
heroku open -a kayasprasha-clinic-web
```

---

## Verification

```bash
# Test backend
curl https://kayasprasha-clinic-api.herokuapp.com/api/health

# Open frontend
heroku open -a kayasprasha-clinic-web

# Check configs
heroku config -a kayasprasha-clinic-api

# View logs
heroku logs -a kayasprasha-clinic-api
heroku logs -a kayasprasha-clinic-web
```

---

## Useful Commands

```bash
# Restart app
heroku restart -a kayasprasha-clinic-api
heroku restart -a kayasprasha-clinic-web

# View app info
heroku apps:info -a kayasprasha-clinic-api
heroku apps:info -a kayasprasha-clinic-web

# View metrics
heroku metrics -a kayasprasha-clinic-api

# Set config variable
heroku config:set -a kayasprasha-clinic-api KEY=VALUE

# View config
heroku config -a kayasprasha-clinic-api

# List all apps
heroku apps

# Delete app
heroku apps:destroy --app kayasprasha-clinic-api --confirm kayasprasha-clinic-api
```

---

## After Deployment

```bash
# Get backend URL
heroku apps:info -a kayasprasha-clinic-api
# URL will be: https://kayasprasha-clinic-api.herokuapp.com

# Get frontend URL
heroku apps:info -a kayasprasha-clinic-web
# URL will be: https://kayasprasha-clinic-web.herokuapp.com

# Test login
# Visit: https://kayasprasha-clinic-web.herokuapp.com
# Email: admin@kayasprasha.com
# Password: admin123
```

---

## If Something Goes Wrong

```bash
# Check logs
heroku logs --tail -a kayasprasha-clinic-api

# Restart
heroku restart -a kayasprasha-clinic-api

# Check if Heroku is having issues
heroku status

# Rebuild and deploy
cd backend
git add .
git commit -m "Fix"
git push heroku main
```

---

## Environment Variables Quick Setup

```bash
# Set all at once
heroku config:set -a kayasprasha-clinic-api \
  FLASK_ENV=production \
  SECRET_KEY=$(openssl rand -hex 32) \
  JWT_SECRET=$(openssl rand -hex 32)

# Verify
heroku config -a kayasprasha-clinic-api
```

---

## Your URLs After Deployment

```
Backend:  https://kayasprasha-clinic-api.herokuapp.com
Frontend: https://kayasprasha-clinic-web.herokuapp.com
```

---

**Copy the sections above and run them in order!** 🚀
