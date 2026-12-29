#!/usr/bin/env bash
# TaxVault India Launch Script
# Starts FastAPI (:8008) and Next.js (:3000) concurrently

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

BACKEND_PORT="${BACKEND_PORT:-8008}"
FRONTEND_PORT="${FRONTEND_PORT:-3000}"
export BACKEND_URL="http://127.0.0.1:${BACKEND_PORT}"

echo "🚀 TaxVault India - TY 2026-27 Starting"
echo "========================================"

source .venv/bin/activate

cleanup() {
    echo ""
    echo "🛑 Stopping TaxVault India..."
    kill "${FASTAPI_PID:-}" "${NEXTJS_PID:-}" 2>/dev/null || true
    wait "${FASTAPI_PID:-}" "${NEXTJS_PID:-}" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "🐍 Starting FastAPI on :${BACKEND_PORT}..."
(cd backend && uvicorn main:app --host 127.0.0.1 --port "$BACKEND_PORT" --reload) &
FASTAPI_PID=$!

echo "⚡ Starting Next.js on :${FRONTEND_PORT}..."
(cd frontend && npx next dev -p "$FRONTEND_PORT") &
NEXTJS_PID=$!

echo ""
echo "========================================"
echo "✅ TaxVault India is starting!"
echo ""
echo "📍 Next.js (Frontend): http://localhost:${FRONTEND_PORT}"
echo "   • Dashboard  : http://localhost:${FRONTEND_PORT}"
echo "   • Upload     : http://localhost:${FRONTEND_PORT}/upload"
echo "   • Sample Data: http://localhost:${FRONTEND_PORT}/sample_data"
echo ""
echo "📍 FastAPI (Backend):  http://localhost:${BACKEND_PORT}"
echo "   • Health:    GET /health"
echo "   • Rule sync: GET /api/rules/sync"
echo "   • Docs:      GET /docs"
echo ""
echo "🛑 Press Ctrl+C to stop both servers"
echo "========================================"

wait "$FASTAPI_PID" "$NEXTJS_PID"
