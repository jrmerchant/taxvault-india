#!/usr/bin/env bash
# TaxVault India Setup Script (macOS/Linux)
# Zero cloud data leakage, zero telemetry, zero external SaaS dependencies

set -euo pipefail

echo "🦠 TaxVault India - TY 2026-27 Setup"
echo "===================================="

# ------- Detect Platform -------
UNAME=$(uname -s)
if [[ "$UNAME" == "Darwin" ]]; then
    echo "� macOS detected"
    IS_MAC=true
elif [[ "$UNAME" == "Linux" ]]; then
    echo "🐧 Linux detected"
    IS_MAC=false
else
    echo "❌ Unsupported platform: $UNAME"
    exit 1
fi

# ------- Install Python -------
echo "🔧 Installing Python dependencies..."
python3 -version 2>/dev/null || {
    echo "❌ Python 3.12+ not found"
    if [[ "$IS_MAC" == "true" ]]; then
        brew install python@3.12 2>&1 | tail -5
    fi
}
python3 --version

# ------- Create venv -------
echo "📦 Creating virtual environment..."
python3 -m venv .venv
source .venv/bin/activate

# ------- Upgrade pip -------
pip install --upgrade pip setuptools wheel 2>&1 | tail -1

# ------- Install deps -------
echo "📚 Installing backend Python packages..."
pip install -r requirements.txt 2>&1 | tail -5

# ------- Initialize SQLite -------
echo "🗄️ Initializing SQLite database..."
python3 - << 'PYEOF'
from database import init_db
init_db()
print("✅ Database initialized: tax_vault.db")
PYEOF

# ------- Install Node.js deps -------
echo "📦 Installing frontend packages..."
cd frontend
npm install 2>&1 | tail -5
cd ..

# ------- Final check -------
echo ""
echo "===================================="
echo "✅ TaxVault India is ready!"
echo ""
echo "📦 Next steps:"
echo "   1. Review ty_2026_27.json tax slabs"
echo "   2. Run: ./start.sh"
echo "   3. Open: http://localhost:3000"
echo "   4. Try: /sample_data suite"
echo ""
