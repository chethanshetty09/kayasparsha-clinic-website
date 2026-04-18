#!/bin/bash

# 🚀 Kayasprasha Clinic - Quick Deployment Script
# Run this script to get everything up and running

set -e  # Exit on error

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}================================================${NC}"
echo -e "${BLUE}  🌿 Kayasprasha Clinic - Deployment Script 🌿${NC}"
echo -e "${BLUE}================================================${NC}\n"

# Check prerequisites
echo -e "${YELLOW}Checking prerequisites...${NC}"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 not found. Please install Python 3.8+${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Python 3 found${NC}"

# Check Node.js
if ! command -v node &> /dev/null; then
    echo -e "${RED}❌ Node.js not found. Please install Node.js 14+${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Node.js found${NC}"

# Check npm
if ! command -v npm &> /dev/null; then
    echo -e "${RED}❌ npm not found. Please install npm${NC}"
    exit 1
fi
echo -e "${GREEN}✓ npm found${NC}\n"

# Backend Setup
echo -e "${YELLOW}Setting up Backend...${NC}"

cd backend

# Create virtual environment if not exists
if [ ! -d "venv" ]; then
    echo -e "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate || . venv/Scripts/activate

# Install dependencies
echo -e "Installing Python dependencies..."
pip install -q -r requirements.txt

# Create .env if not exists
if [ ! -f ".env" ]; then
    echo -e "Creating .env file from template..."
    cp .env.example .env
    echo -e "${YELLOW}⚠️  Please edit backend/.env with your settings${NC}"
fi

echo -e "${GREEN}✓ Backend setup complete${NC}\n"

# Frontend Setup
echo -e "${YELLOW}Setting up Frontend...${NC}"

cd ../frontend

# Install npm packages
echo -e "Installing npm packages..."
npm install -q

echo -e "${GREEN}✓ Frontend setup complete${NC}\n"

# Summary
echo -e "${BLUE}================================================${NC}"
echo -e "${GREEN}✅ Setup Complete!${NC}"
echo -e "${BLUE}================================================${NC}\n"

echo -e "${YELLOW}To start the application:${NC}\n"

echo -e "${BLUE}Terminal 1 (Backend):${NC}"
echo -e "cd backend"
echo -e "source venv/bin/activate  # macOS/Linux"
echo -e "# or"
echo -e "venv\\Scripts\\activate    # Windows"
echo -e "python app.py\n"

echo -e "${BLUE}Terminal 2 (Frontend):${NC}"
echo -e "cd frontend"
echo -e "npm start\n"

echo -e "${YELLOW}Then open: ${NC}${GREEN}http://localhost:3000${NC}\n"

echo -e "${YELLOW}Login with:${NC}"
echo -e "Email: admin@kayasprasha.com"
echo -e "Password: admin123\n"

echo -e "${YELLOW}⚠️  IMPORTANT:${NC}"
echo -e "1. Change admin password before production"
echo -e "2. Edit backend/.env with your settings"
echo -e "3. Read DEPLOY_END_TO_END.md for deployment guides\n"

echo -e "${GREEN}Happy healing! 🌿${NC}\n"
