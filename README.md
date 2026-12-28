# TaxVault India (`taxvault-india`)

> **Free, open-source, local-first Indian Income Tax Filing for TY 2026–27**
> Governed by: Income-tax Act, 2025 | Income-tax Rules, 2026 | Finance Act, 2026

## 🎯 Mission

TaxVault India is a **complete**, **free**, **open-source**, **local-first** Indian Income Tax Filing web application for **Tax Year 2026–27**. Zero cloud data leakage, zero telemetry, zero external SaaS dependencies. All tax arithmetic uses Python's `Decimal` module with exact Indian rounding rules.

## ✨ Key Features

- **Deterministic Tax Engine**: Python `Decimal`-based calculations with statutory rounding (nearest rupee / tens per Income-tax Act, 2025)
- **All 5 Income Heads**: Salary, House Property, Business/Profession, Capital Gains (Short-term & Long-term), Other Sources (incl. Crypto/VDA)
- **Regime Selector**: New Regime Sec 115ACA vs Old Regime with full 80C/80D deductions
- **Form 16, AIS, 26AS Auto-Import**: PDF/JSON parsers with auto-Password unlock (PAN + DOB)
- **Crypto/VDA Engine**: 30% flat tax + 1% TDS (Sec 393 / 194S) reconciliation
- **Presumptive Taxation**: Sec 44AD / 44ADA / 44AE with double-entry ledger
- **3-Way Reconciliation**: AIS vs 26AS vs Bank/Crypto discrepancy state machine
- **ITR Generators**: ITR-1, ITR-2, ITR-3, ITR-4 JSON schema validation
- **Tax Computation PDF**: Report + CPC Bengaluru Post-Filing Kit (ITR-V Speed Post label)
- **Full Audit Trail**: SQLite with immutable audit logs

## 🚀 Quickstart

```bash
# 1. Install
./setup.sh

# 2. Start both services
./start.sh

# 3. Open browser
open http://localhost:3000

# 4. Upload sample data or use /sample_data suite
```

## 📦 Sample Data Suite (Anonymous)

Run end-to-end immediately with synthetic fixtures:

```bash
open http://localhost:3000/sample_data
```

Contains anonymized synthetic test fixtures:
- `ais_sample.json` - AIS JSON from Income Tax Department
- `form16_sample.pdf` - Form 16 (Part A & B) with password: `panlower_ddmmyyyy`
- `bank_sample.csv` - Bank statement CSV
- `crypto_sample.csv` - Crypto VDA transactions
- `deductions_sample.json` - 80C/80D proof declarations

All data is **100% synthetic** and **anonymized**. No real PANs, Aadhaar, or financial data.

## 🏗️ Architecture

```mermaid
flowchart TD
    subgraph Frontend [Next.js 14 (App Router)]
        direction LR
        UI["/upload / dashboard / comparator / exports"]
        Dropzone["react-dropzone drag-and-drop"]
        RegimeCmp["Regime Comparator (New vs Old)"]
        Discrepancy["Discrepancy Drawer (AIS vs 26AS vs Bank)"]
        ExportModal["Filing Export Modal"]
    end

    subgraph Backend [FastAPI (Python 3.12)]
        direction LR
        Main["main.py: CORS, lifecycle, health, rule sync"]
        DB["SQLite tax_vault.db with audit-trail"]
        Rules["ty_2026_27.json tax slabs & CII"]
        Engine["tax_engine.py: Deterministic TY 2026-27"]
        VDA["vda_engine.py: 30% flat + 1% TDS"]
        Ledger["ledger_engine.py: 44AD/44ADA double-entry"]
        Reconciler["reconciler.py: 3-way reconciliation"]
        Exporters["itr_json.py + pdf_kits.py"]
        Parsers["router.py + document parsers"]
    end

    UI -->|HTTP| Main
    Main -->|SQL| DB
    Main -->|Load| Rules
    Main -->|Compute| Engine
    Main -->|Crypto| VDA
    Main -->|Business| Ledger
    Engine -->|Reconcile| Reconciler
    Reconciler -->|Export| Exporters
    Parsers -->|Data| Main
```

## 🔒 Privacy & Security Guarantees

| Guarantee | Status |
|-----------|--------|
| Zero cloud data leakage | ✅ All processing local-only |
| Zero telemetry | ✅ No analytics, no tracking |
| Zero external SaaS dependencies | ✅ Self-contained |
| Financial data stays on disk | ✅ SQLite only, no uploads to cloud |
| Anonymized sample data only | ✅ No real user data in repo |
| MIT License - free to fork | ✅ Open source |

## 📄 Legal Disclaimer

**TaxVault India is open-source software for educational and reference purposes only.** It does not constitute professional tax advice. All calculations should be verified with the official Income Tax Department portals (e-filing portal) and a qualified Chartered Accountant before filing. The project authors are not liable for any tax liability arising from use of this software.

> "This tool computes tax as per Income-tax Act, 2025, Rules 2026, and Finance Act 2026.
> Always cross-verify with the official e-filing portal before submitting ITR."

## 🛠️ Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14 (App Router), TypeScript, Tailwind CSS, Lucide Icons |
| Backend | FastAPI, Python 3.12, SQLite |
| Parsing | pikepdf, pdfplumber, pymupdf, openpyxl, pandas |
| PDF Generation | reportlab, reportkit |
| ITR JSON | Custom schema validation vs Income Tax Department formats |
| Styling | Tailwind CSS v3, custom Indian design system |

## 📜 License

MIT License (Copyright 2026 TaxVault India Contributors)

## 🤝 Contributing

See `CONTRIBUTING.md` (in development). Pull requests welcome for:
- Additional document parsers
- Tax law updates (Finance Act amendments)
- ITR form schema improvements
- UI/UX enhancements
- Test suite expansion

---

**Built with ❤️ for the Indian taxpayer community**
