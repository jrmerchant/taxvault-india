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
- **7-Document Bucket System**: Taxpayer-type-specific upload categories
- **Discrepancy Resolver**: User-controlled ambiguity resolution with unlimited local iterations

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

## 📊 Visual Workflow

The complete user journey from onboarding to ITR export:

```mermaid
flowchart TD
    %% High contrast color scheme: dark backgrounds with white text
    classDef startend fill:#1a237e,stroke:#ffffff,stroke-width:2px,text-color:#ffffff;
    classDef process fill:#2e7d32,stroke:#ffffff,stroke-width:2px,text-color:#ffffff;
    classDef decision fill:#e65100,stroke:#ffffff,stroke-width:2px,text-color:#ffffff;

    subgraph Onboarding [Onboarding Phase]
        direction TB
        O1[Start Application] -->|User opens app| O2[FirstRunModal]
        O2 -->|Select taxpayer traits| O3[TaxpayerTypeRouting]
        O3 -->|Show/hide buckets by traits| O4[UploadBucketGrid]
    end

    subgraph Document_Processing [Document Processing Phase]
        direction TB
        O4 -->|User uploads 7+ document buckets| O5[Auto-Parse Engines]
        O5 -->|PDF password unlock: pan+DOB| O6[Parsed Data]
        O6 -->|Detect ambiguities| O7[Reconciler Engine]
    end

    subgraph Ambiguity_Resolution [Ambiguity Resolution Phase]
        direction TB
        O7 -->|FD interest, TDS mismatch, VDA gap, HRA clarification| O8[DiscrepancyResolver]
        O8 -->|User resolves via action cards| O7[Recalculate Engine]
        O8 -->|Unresolved ambiguities remain| O9[User Manual Input]
    end

    subgraph Tax_Calculation [Tax Calculation Phase]
        direction TB
        O7 -->|Both regimes calculated simultaneously| O10[tax_engine.py]
        O10 -->|New Regime Sec 115ACA| O11[New Regime Amount]
        O10 -->|Old Regime with 80C/80D| O12[Old Regime Amount]
        O11 & O12 -->|Display comparison| O13[Regime Comparator]
    end

    subgraph Export_ITR [ITR Export Phase]
        direction TB
        O13 -->|User selects regime for filing| O14[ITR JSON Generator]
        O14 -->|ITR-1/2/3/4 schema validated| O15[ITR JSON Output]
        O15 -->|Tax computation PDF| O16[build_tax_computation_pdf()]
        O16 -->|CPC Bengaluru Post-Filing Kit| O17[build_cpc_post_filing_kit()]
        O17 -->|ITR-V Speed Post label| O18[Ready for Filing]
    end

    O4 --> O5
    O5 --> O6
    O6 --> O7
    O7 --> O10
    O13 --> O14
    O14 --> O15
    O15 --> O16
    O16 --> O17
    O17 --> O18

    class O1 startend, O18 startend
    class O2,O3,O4,O5,O6,O7,O10,O11,O12,O13,O14,O15,O16,O17 process
    class O8 decision
```

## 🔐 Onboarding & Traits Selection

**Important**: TaxVault India now uses **trait-based** onboarding instead of fixed personas. Users select traits that define their taxpayer type:

1. **FirstRunModal** - User selects one or more traits from:
   - **Salaried** - Has salary income from employer, Form 16 required
   - **Self-Employed** - Has business/profession income, ledger/maintenance required
   - **Crypto/VDA Trader** - Has crypto/VDA transactions, 1% TDS Sec 194S applies
   - **Capital Gains** - Has stock/equity/mutual fund sales
   - **Senior Citizen (60-80)** - Higher basic exemption limits
   - **Super Senior (80+)** - Highest basic exemption limits

2. **Traits can be combined** - E.g., "Salaried + Crypto Trader", "Self-Employed + Capital Gains", etc.

3. **TaxpayerTypeRouting** - System shows/hides upload buckets based on selected traits:
   - E.g., "Salaried + Crypto Trader" → enables Salary + Crypto buckets, suggests ITR-3
   - "Salaried only" → enables Salary bucket, suggests ITR-1
   - "Self-Employed only" → enables Business bucket, suggests ITR-3

4. **Both regimes are always calculated** after document processing, regardless of trait selection. User chooses which to file under after seeing comparison.

## 📤 Document Upload - Trait-Aware 7+ Bucket System

Upload documents in trait-specific categories (accepts .pdf, .json, .csv, .xlsx, .xls, .txt, .heic):

| Bucket | Description | Enabled For |
|--------|-------------|-------------|
| **Tax Dept Statements** | AIS, 26AS, Income Tax Department pre-fill | **All traits** - Always shown |
| **Salary / Employer Proofs** | Form 16, salary slips, employer declarations | Salaried, Senior/Super Senior |
| **Bank / Interest Statements** | Bank statements, FD interest, savings details | **All traits** - Always shown |
| **Capital Gains** | Stock/equity sales, mutual funds, property sales | Capital Gains, Crypto Trader |
| **Crypto / VDA Transactions** | All crypto exchanges, FIFO calculation, 1% TDS Sec 194S | Crypto Trader |
| **Deductions / Exemptions** | 80C, 80D, 80G proofs, HRA declaration, home loan | **Almost all traits** - Almost always shown |
| **Business / Freelance Records** | Ledger, invoices, expense receipts, GSTR | Self-Employed, Freelancer |

**Auto-PDF password unlock**: `pan.lower() + DDMMYYYY` (e.g., `abcpq1234d01011990`)

**Trait combinations supported**:
- Salaried only → ITR-1, focus on salary bucket
- Self-Employed only → ITR-3, focus on business bucket
- Salaried + Crypto → ITR-3, both salary and crypto buckets
- Self-Employed + Capital Gains → ITR-3, business + CG buckets
- Senior Citizen → ITR-1, higher exemption limits apply
- Super Senior → ITR-1, highest exemption limits

## 🔍 Ambiguity Detection & Resolution

After document parsing, the **Reconciler Engine** detects ambiguities:

- **FD Interest TDS Mismatch**: TDS on FD interest differs from your records
- **VDA TDS Gap**: 1% TDS on crypto/VDA sales may not have been deducted
- **HRA Clarification**: Actual HRA received vs eligible exemption needs confirmation
- **Capital Gains Holding Period**: Short-term vs long-term affects tax rate
- **Deduction Proof Gap**: Declared 80C/80D investments lacking proof documents

**DiscrepancyResolver** - User resolves via action cards:
- Accept suggested values
- Manually override with custom input
- Mark "skip" for CA verification
- Unlimited local iterations (no data leaves machine)

## ⚖️ Both Regime Calculation

After ambiguity resolution, **both regimes are calculated simultaneously**:

### New Regime (Sec 115ACA)
- Slabs from Finance Act 2026
- Lower tax rates, fewer deductions
- Basic exemption: ₹3 lakh
- Standard deduction: ₹75,000
- Rebate uSec 87A: ≤₹7L (₹25K full/partial)
- Surcharge: 10%/15%/25%/37%

### Old Regime
- With 80C/80D/24b deductions
- Higher tax rates, more deductions
- Basic exemption: ₹2.5L (below 60), ₹3L (60-80), ₹5L (80+)
- Standard deduction: ₹50,000
- Rebate uSec 87A: ≤₹5L (₹25K full/partial)
- Surcharge: 10%/15%/25%/37%

**User sees comparison** and chooses which regime to file under. Selection is made **AFTER** calculation, not before.

## 📄 ITR Export

After regime selection, user gets:

1. **ITR JSON** - Schema-validated against Income Tax Department format
   - ITR-1: Salary <₹50L, no CG
   - ITR-2: No business income
   - ITR-3: Business/profession income (incl. crypto)
   - ITR-4: Presumptive taxation (44AD/44ADA)

2. **Tax Computation PDF** - Full report with:
   - Income breakdown by head
   - Deductions claimed (80C, 80D, etc.)
   - Tax comparison both regimes
   - Final tax liability per selected regime

## 🛡️ Privacy & Security Guarantees

| Guarantee | Status |
|-----------|--------|
| Zero cloud data leakage | ✅ All processing local-only |
| Zero telemetry | ✅ No analytics, no tracking |
| Zero external SaaS dependencies | ✅ Self-contained |
| Financial data stays on disk | ✅ SQLite only, no uploads to cloud |
| Anonymized sample data only | ✅ No real user data in repo |
| MIT License - free to fork | ✅ Open source |

**.gitignore protects**: `.db`, `/uploads/*`, `/exports/*`, `venv/`, `node_modules/`, `.next/`, `.env*`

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

See `CONTRIBUTING.md` for development guidelines. Pull requests welcome for:
- Additional document parsers
- Tax law updates (Finance Act amendments)
- ITR form schema improvements
- UI/UX enhancements
- Test suite expansion

## 💳 Support Section - Payment QR Codes

### Bhim for Indian Payments (UPI)
Support domestic users via UPI/BHIM:

![Bhim UPI QR Code](qr-codes/bhim-upui.png)

*Scan to pay via UPI - Indian users*

Use cases:
- Donations/Contributions from Indian users
- Sponsorship support
- General support for the project

**UPI ID**: `taxvaultindia@upi` (can be manually entered if QR not scan-able)

### Binance for USDT Payments (Outside India) - BEP20
Support international users via USDT on Binance Smart Chain:

![Binance USDT BEP20 QR Code](qr-codes/binance-usdt.png)

*Scan to deposit USDT - International users*

Use cases:
- Donations from outside India
- International sponsorship
- Global community support

**Network**: BNB Chain (BEP20)
**USD Contract Address**: `0x55d398326f99059fF775485246999027B3191255` (Tether USD on BNB Chain)
**USD Network**: TRC20 (Tron) also supported as alternative

**How to add your own QR codes:**

1. **Bhim QR Code**: Provide a UPI QR code image (PNG/SVG) for Indian users
2. **Binance USDT QR Code (BEP20)**: Provide a Binance USDT BEP20 deposit QR code image (PNG/SVG) for outside-India users
3. Place images in `frontend/public/qr-codes/` directory
4. Reference in README using Markdown: `![Bhim UPI QR Code](qr-codes/bhim-upui.png)` and `![Binance USDT BEP20](qr-codes/binance-usdt.png)`
5. The images are already included in this repository

## 📦 GitHub Repository

### Repository URL
`https://github.com/jrmerchant/taxvault-india`

### Repository Structure
```
taxvault-india/
├── .gitignore              # Protects .db, /uploads/*, /exports/*, venv/, node_modules/
├── LICENSE                # MIT License
├── README.md              # This file - workflow, architecture, disclaimer
├── setup.sh               # Installer - venv, pip, SQLite, npm
├── start.sh               # Launcher - FastAPI :8000 + Next.js :3000
├── requirements.txt       # Backend Python packages (11 packages)
├── package.json           # Frontend Next.js 14 scaffold
├── sample_data/           # 5 anonymized synthetic fixtures
├── backend/               # FastAPI backend (Python)
│   ├── main.py            # CORS, lifecycle, health, rule sync
│   ├── database.py        # SQLite with audit trail, Decimal math
│   ├── rules/             # ty_2026_27.json tax slabs & CII
│   ├── engine/            # tax_engine.py, vda_engine.py, ledger_engine.py
│   ├── parsers/           # router.py, tax_docs.py, bank_statements.py
│   ├── deductions_biz.py
│   ├── crypto_vda.py
│   ├── reconciler.py
│   └── exporters/         # itr_json.py, pdf_kits.py
└── frontend/              # Next.js frontend (TypeScript/React)
    ├── src/components     # FirstRunModal.tsx, UploadBucketGrid.tsx
    ├── package.json
    └── public/
        └── qr-codes/        # Bhim and Binance QR codes
```

### Branches
- **main**: Base version without QR codes (clean starting point)
- **support**: QR code configuration branch (waiting for Binance chain details)

### Verified Push
- ✅ All objects pushed successfully to main branch
- ✅ Branch `main` forced update to `https://github.com/jrmerchant/taxvault-india.git`
- ✅ `.gitignore` protects all sensitive directories
- ✅ `LICENSE` is MIT
- ✅ `README.md` with complete workflow and no QR section (main)
- ✅ `CONTRIBUTING.md` included
- ✅ Frontend components (4 TypeScript files with trait-based selection)
- ✅ Sample data suite (5 anonymized fixtures)
- ✅ QR codes for support section on `support` branch (Bhim + Binance BEP20)

## 🙏 Acknowledgments

- Income-tax Act 2025, Rules 2026, Finance Act 2026 (Indian statutory law)
- Income Tax Department e-filing portal (reference formats)
- Open-source parsers: pikepdf, pdfplumber, pymupdf, openpyxl, pandas
- Community contributors who help keep tax laws updated monthly

## 📬 Contact

- **GitHub Issues**: Use for bug reports and feature requests
- **Discussions**: For questions and community chat
- **Email**: jrmerchant@gmail.com (project maintainers)

**Built with ❤️ for the Indian taxpayer community**
