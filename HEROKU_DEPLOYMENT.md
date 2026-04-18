# 🚀 Heroku Deployment Guide

## What is Heroku?
Heroku is a cloud platform that makes deploying applications easy. You can have your Kayasprasha clinic app live on the internet in 20 minutes!

---

## ⚠️ Important Note
Your backend is currently configured to run on **port 5001**. Heroku will automatically assign a port, so this will work fine on Heroku.

---

## Step 1: Install Heroku CLI

### macOS
```bash
brew tap heroku/brew && brew install heroku
```

### Windows
Download from: https://devcenter.heroku.com/articles/heroku-cli

### Linux
```bash
curl https://cli-assets.heroku.com/install.sh | sh
```

### Verify Installation
```bash
heroku --version
```

---

## Step 2: Login to Heroku

```bash
heroku login
```

This opens your browser to login. If you don't have an account, create one at https://signup.heroku.com (free)

Verify login:
```bash
heroku auth:whoami
```

---

## Step 3: Create Backend App on Heroku

```bash
cd backend

# Create Heroku app for backend
heroku create kayasprasha-clinic-api

# You should see:
# Creating app... done, ⬢ kayasprasha-clinic-api
# https://kayasprasha-clinic-api.herokuapp.com/
```

**Note the URL:** `https://kayasprasha-clinic-api.herokuapp.com` (you'll need this later)

---

## Step 4: Create Frontend App on Heroku

```bash
cd ../frontend

# Create Heroku app for frontend
heroku create kayasprasha-clinic-web

# You should see:
# Creating app... done, ⬢ kayasprasha-clinic-web
# https://kayasprasha-clinic-web.herokuapp.com/
```

---

## Step 5: Configure Backend Environment Variables

```bash
cd ../backend

# Set environment variables on Heroku
heroku config:set -a kayasprasha-clinic-api FLASK_ENV=production
heroku config:set -a kayasprasha-clinic-api SECRET_KEY=$(openssl rand -hex 32)
heroku config:set -a kayasprasha-clinic-api JWT_SECRET=$(openssl rand -hex 32)

# Optional: If using Twilio for SMS
heroku config:set -a kayasprasha-clinic-api TWILIO_ACCOUNT_SID=your_sid
heroku config:set -a kayasprasha-clinic-api TWILIO_AUTH_TOKEN=your_token
heroku config:set -a kayasprasha-clinic-api TWILIO_PHONE=+1234567890
```

**Verify the variables were set:**
```bash
heroku config -a kayasprasha-clinic-api
```

---

## Step 6: Create Procfile for Backend

Create this file in the `backend/` folder:

**File:** `backend/Procfile`

```
web: python app.py
```

Save it (no file extension).

---

## Step 7: Deploy Backend to Heroku

```bash
cd backend

# Initialize git if not already done
git init

# Add all files
git add .

# Commit
git commit -m "Deploy Kayasprasha Clinic Backend"

# Deploy to Heroku
git push heroku main

# If using 'master' branch instead:
# git push heroku master
```

**Watch the logs:**
```bash
heroku logs --tail -a kayasprasha-clinic-api
```

You should see:
```
 ✓ Database initialized successfully!
 * Running on http://0.0.0.0:5001
```

---

## Step 8: Test Backend API

```bash
# Get backend URL
heroku apps:info -a kayasprasha-clinic-api

# Test the API
curl https://kayasprasha-clinic-api.herokuapp.com/api/health

# Expected response:
# {"status":"ok","message":"Kayasprasha Clinic API is running"}
```

✅ **Backend is live!**

---

## Step 9: Update Frontend API URL

**File:** `frontend/src/services/api.js`

**Change line 9 from:**
```javascript
const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';
```

**To:**
```javascript
const API_URL = process.env.REACT_APP_API_URL || 'https://kayasprasha-clinic-api.herokuapp.com/api';
```

---

## Step 10: Create .env.production for Frontend

**File:** `frontend/.env.production`

```
REACT_APP_API_URL=https://kayasprasha-clinic-api.herokuapp.com/api
```

---

## Step 11: Build Frontend

```bash
cd frontend

# Build for production
npm run build

# You should see:
# > react-scripts build
# Creating an optimized production build...
# The build folder is ready to be deployed.
```

---

## Step 12: Deploy Frontend to Heroku

```bash
cd frontend

# Initialize git if not already done
git init

# Add Procfile for frontend
echo "web: npx serve -s build -l 3000" > Procfile

# Add all files
git add .

# Commit
git commit -m "Deploy Kayasprasha Clinic Frontend"

# Deploy to Heroku
git push heroku main
```

**Watch the logs:**
```bash
heroku logs --tail -a kayasprasha-clinic-web
```

---

## Step 13: Open Your Live Application

```bash
# Open backend
heroku open -a kayasprasha-clinic-api

# Open frontend
heroku open -a kayasprasha-clinic-web
```

Or visit directly:
- **Frontend:** https://kayasprasha-clinic-web.herokuapp.com
- **Backend:** https://kayasprasha-clinic-api.herokuapp.com/api/health

---

## Step 14: Test Live Application

1. Open frontend URL
2. Login with:
   - Email: `admin@kayasprasha.com`
   - Password: `admin123`
3. Test features:
   - Register patient
   - Fill medical form
   - Create invoice
   - Download report

✅ **Your app is live!**

---

## 🎯 Verification Checklist

- [ ] Backend app created on Heroku
- [ ] Frontend app created on Heroku
- [ ] Environment variables set for backend
- [ ] Procfile created in backend folder
- [ ] Backend deployed successfully
- [ ] Backend API responding (curl test passed)
- [ ] Frontend API URL updated
- [ ] Frontend built successfully
- [ ] Frontend deployed successfully
- [ ] Can access frontend URL
- [ ] Can login to application
- [ ] Can test basic features

---

## 🆘 Troubleshooting

### Backend not starting
```bash
# Check logs
heroku logs --tail -a kayasprasha-clinic-api

# Look for errors related to:
# - Database
# - Python packages
# - Environment variables
```

### Database initialization error
```bash
# The database is created automatically on first run
# If you get errors, the database should be recreated on next deploy
```

### Frontend can't connect to backend
1. Verify backend API URL in `frontend/src/services/api.js`
2. Verify backend is running: `curl https://kayasprasha-clinic-api.herokuapp.com/api/health`
3. Check browser console (F12) for errors
4. Check CORS settings in backend/app.py

### "No such file or directory" error
```bash
# Make sure you're in the right directory
# For backend: cd backend && git push heroku main
# For frontend: cd frontend && git push heroku main
```

### Port errors
```bash
# Heroku assigns ports dynamically
# The app.py uses port 5001 locally but Heroku will use $PORT
# Make sure Flask is configured to use os.environ.get('PORT', 5000)
```

---

## 📊 Heroku Free Tier Limits

- **Dyno hours:** 550/month (free tier)
- **Sleep:** App sleeps after 30 minutes of inactivity (normal for free tier)
- **Database:** PostgreSQL add-on available (paid)

For production, upgrade to paid dyno ($7/month per app).

---

## 📈 Next Steps (Optional)

### Setup Custom Domain
```bash
heroku domains:add www.kayasprasha.clinic -a kayasprasha-clinic-web
```

Then update your domain registrar to point to Heroku.

### Enable HTTPS
```bash
heroku certs:auto:enable -a kayasprasha-clinic-web
```

### Setup Database Backups
```bash
heroku addons:create heroku-postgresql:hobby-dev -a kayasprasha-clinic-api
```

### Monitor App Performance
```bash
heroku metrics -a kayasprasha-clinic-api
```

---

## 🚀 Your Live URLs

**Backend API:**
```
https://kayasprasha-clinic-api.herokuapp.com
```

**Frontend Application:**
```
https://kayasprasha-clinic-web.herokuapp.com
```

---

## ✅ Success!

Your Kayasprasha Clinic AI SaaS application is now **live on the internet**! 🎉

Share these URLs with your team and start using it in production!

---

## 📞 Support

### If something goes wrong:

1. **Check logs:**
   ```bash
   heroku logs --tail -a kayasprasha-clinic-api
   heroku logs --tail -a kayasprasha-clinic-web
   ```

2. **Restart app:**
   ```bash
   heroku restart -a kayasprasha-clinic-api
   heroku restart -a kayasprasha-clinic-web
   ```

3. **Check status:**
   ```bash
   heroku status
   ```

4. **Review Heroku docs:**
   https://devcenter.heroku.com/

---

**Congratulations on your deployment! 🌿**

Your Kayasprasha Clinic application is now accessible from anywhere in the world!

Next: Train your staff to use the system and start managing patients digitally.
