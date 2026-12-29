# TaxVault India (`taxvault-india`)

> **Free, open-source, local-first Indian Income Tax Filing for TY 2026–27**
> All processing stays on your machine — zero cloud uploads, zero telemetry, zero external SaaS dependencies.

---

## ✨ Key Features

- **Deterministic Tax Engine (`Decimal`)**: Exact progressive slab arithmetic with Indian statutory rounding (`ROUND_HALF_UP`).
- **Accurate Regime Comparison**:
  - **New Regime (Sec 115BAC)**: Uniform slabs across ages (`0–4L 0%`, `4–8L 5%`, `8–12L 10%`, `12–16L 15%`, `16–20L 20%`, `20–24L 25%`, `24L+ 30%`), `₹75,000` standard deduction (salaried/pensioners), Sec 87A rebate up to `₹60,000` (taxable income ≤ `₹12L`) with marginal relief above `₹12L`, surcharge capped at `25%`, 4% cess.
  - **Old Regime**: Age-based slabs (`<60`: ₹2.5L exempt, `60–79`: ₹3L exempt, `80+`: ₹5L exempt), `₹50,000` standard deduction (salaried/pensioners), Chapter VI-A deductions applied once, Sec 87A rebate up to `₹12,500` (taxable income ≤ `₹5L`), surcharge up to `37%` (>₹5 Cr), 4% cess.
- **Special-Rate Taxes & Tax Credits**: Optional STCG u/s 111A (`20%`), LTCG u/s 112A (`12.5%` above `₹1.25L`), VDA u/s 115BBH (`30%`), and TDS/Advance Tax credits → `balance_tax_payable` or `refund_due`.
- **Statutory Deductions Helper (`POST /api/deductions/calculate`)**:
  - Sec 80C (`₹1,50,000` combined cap across investments + full-time child tuition fees, **max 2 children**)
  - Sec 80D (`₹25k`/`₹50k` self/family + `₹25k`/`₹50k` parents)
  - Sec 80CCD(1B) NPS (`₹50,000` Old Regime) & Sec 80CCD(2) employer NPS (`14%` New Regime; `10%` private / `14%` govt Old Regime)
  - Sec 24(b) home loan interest (`₹2,00,000`), Sec 80TTA/80TTB (`₹10k`/`₹50k`), Sec 10(13A) HRA exemption (least of 3), and Sec 10(14) children education/hostel allowances (max 2 children).
- **Document Upload & Local Parsing (`POST /api/documents/upload`)**:
  - Supports **Form 16 PDF**, **Salary Slip PDF/CSV** (with Form 16 de-duplication warning), **AIS JSON**, **TIS JSON**, **ITD Pre-fill JSON**, **Form 26AS PDF**, **Bank Statement CSV/XLSX/XLS**, **Broker Capital Gains CSV** (Zerodha/Groww/Upstox style), **Crypto/VDA CSV**, and **Deductions JSON**.
  - Accepts optional **PAN + DOB (`DDMMYYYY` or `YYYY-MM-DD`)** to unlock password-protected PDFs locally.
  - Persists uploaded records directly to local SQLite (`tax_vault.db`).
- **Local-First Rule Updates (Zero User Data Sent)**:
  - `GET /api/rules/sync` — shows active local rules source (`bundled` vs `local_override`) and SHA-256 (no outbound calls).
  - `POST /api/rules/import` — manually import a local rules JSON file (validated + optional SHA-256 verification).
  - `POST /api/rules/check-update` — strictly opt-in anonymous HTTPS pull of a static rules manifest (no PAN, cookies, or telemetry; returns `offline_mode` when no manifest URL is configured).
- **Working Next.js 14 App Router UI**: Dashboard (`/`), Upload (`/upload`), and Sample Data (`/sample_data`) proxying `/api/*` and `/health` to FastAPI.

---

## 🚀 Prerequisites & Quickstart

**Prerequisites:**
- Python 3.12+ (macOS / Linux)
- Node.js 18+ and `npm`

```bash
# 1. Install backend venv, Python packages, SQLite DB, and frontend deps
./setup.sh

# 2. Start FastAPI (:8008) and Next.js (:3000)
./start.sh
```

Then open:
- **Dashboard:** http://localhost:3000
- **Upload:** http://localhost:3000/upload
- **Sample Data:** http://localhost:3000/sample_data
- **API Docs (Swagger):** http://localhost:8008/docs

*(Backend defaults to port `8008` to avoid colliding with common port `8000` services. Override with `BACKEND_PORT=8000 ./start.sh` if desired. Press `Ctrl+C` to stop both servers.)*

---

## 🧪 Run Tests

```bash
source .venv/bin/activate
python3 backend/tests/test_tax_engine.py
```

---

## 📦 Sample Data Suite (Anonymous)

Synthetic, anonymized fixtures in `sample_data/`:
- `ais_sample.json` — AIS JSON
- `form16_sample.pdf` — Form 16 PDF
- `bank_sample.csv` — Bank statement CSV
- `crypto_sample.csv` — Crypto VDA transactions CSV
- `deductions_sample.json` — 80C/80D/tuition fees JSON

---

## 🛡️ Privacy & Security Guarantees

| Guarantee | Status |
|---|---|
| Zero cloud data leakage | ✅ All parsing, calculation, and storage stay local |
| Zero telemetry | ✅ No analytics, no tracking |
| Rule updates are pull-only | ✅ Opt-in anonymous `GET`, SHA-256 verified |
| Financial data stays on disk | ✅ Local SQLite (`tax_vault.db`) |
| Anonymized sample data only | ✅ No real user data in repo |
| MIT License | ✅ Open source |

---

## Support TaxVault India

TaxVault India is free and always will be. If it saves you time, a ⭐ on GitHub helps others find it, and a cup of coffee (or chai, tea, café…) keeps its one human building it.

| From India · UPI | Outside India · USDT (BNB Smart Chain / BEP20) |
| :---: | :---: |
| <img src="frontend/public/qr-codes/upi-bhim.png" alt="BHIM UPI QR Code" width="220" /> | <img src="frontend/public/qr-codes/binance-usdt-bep20.jpg" alt="Binance USDT BEP20 Deposit QR Code" width="220" /> |
| Scan with any UPI app | `0xe68b3c90b26a5bf7ce298be7fe13aafff4b29500` |

**USDT Deposit Details:**
- **Network:** `BSC` — BNB Smart Chain (BEP20)
- **Contract Information:** `***97955`
- **Deposit Address:** `0xe68b3c90b26a5bf7ce298be7fe13aafff4b29500`
- **Minimum Deposit:** `>0.01 USDT`
- **Credited / Unlocked:** `1 Confirmation(s)`

> **Send only USDT on BNB Smart Chain (BEP20) to this address.** Tokens sent on another network (Ethereum/ERC-20, Tron/TRC-20, and so on) can't be recovered. Do not transact with sanctioned entities. Don't send NFTs to this address.

---

## 📄 Legal Disclaimer

TaxVault India is open-source software for educational and reference purposes only. It does not constitute professional tax advice. Always verify calculations with the official Income Tax Department e-filing portal and a qualified Chartered Accountant before filing.

## 📜 License

MIT License (Copyright 2026 TaxVault India Contributors)

## 📬 Contact

- **GitHub Issues:** Bug reports and feature requests
- **Email:** jrmerchant@gmail.com
