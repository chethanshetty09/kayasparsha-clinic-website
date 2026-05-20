#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "==> Building React frontend..."
cd frontend
npm ci
npm run build
cd "$ROOT"

echo "==> Installing Python dependencies..."
cd backend
pip install -r requirements.txt

echo "==> Build complete."
