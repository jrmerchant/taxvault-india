#!/usr/bin/env bash
# TaxVault India Launch Script
# Starts FastAPI (:8000) and Next.js (:3000) concurrently

set -euo pipefail

echo "🚀 TaxVault India - TY 2026-27 Starting"
echo "========================================"

# ------- Activate venv -------
source .venv/bin/activate

# ------- Start FastAPI in background -------
echo "🐍 Starting FastAPI on :8000..."
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
FASTAPI_PID=$!

# ------- Start Next.js in background -------
echo "⚡ Starting Next.js on :3000..."
cd ../frontend
npm run dev &
NEXTJS_PID=$!

cd ..

# ------- Wait and report -------
echo ""
echo "========================================"
echo "✅ TaxVault India is running!"
echo ""
echo "📍 FastAPI (Backend):  http://localhost:8000"
echo "   • Health:    GET /health"
echo "   • Rule sync: GET /api/rules/sync"
echo "   • Docs:      GET /docs"
echo ""
echo "📍 Next.js (Frontend): http://localhost:3000"
echo "   • Dashboard  : http://localhost:3000"
echo "   • Upload     : http://localhost:3000/upload"
echo "   • Sample Data: http://localhost:3000/sample_data"
echo ""
echo "🛑 To stop: kill $FASTAPI_PID $NEXTJS_PID"
echo "========================================"

# ------- Keep script running -------
wait $FASTAPI_PID $NEXTJS_PID
