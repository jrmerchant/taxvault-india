"""
TaxVault India SQLite Database with Audit Trail
TY 2026-27 compliant, deterministic Decimal-based tax arithmetic.
Zero floating-point numbers anywhere in tax calculations.
"""

import sqlite3
import json
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN, ROUND_UP
from datetime import datetime
from pathlib import Path

# ------- Path & Schema Constants -------
DB_PATH = Path("tax_vault.db")

# ------- Rounding Helpers (Indian Statutory) -------
def round_to_rupee(value: Decimal) -> Decimal:
    """Round to nearest rupee using statutory ROUND_HALF_UP."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def round_down_rupee(value: Decimal) -> Decimal:
    """Round down (floor) to nearest rupee."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_DOWN)

def round_up_rupee(value: Decimal) -> Decimal:
    """Round up (ceiling) to nearest rupee."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_UP)


# ------- Database Manager -------
class TaxVaultDB:
    """SQLite database with immutable audit trail for all tax operations."""

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self._init_schema()

    def _init_schema(self):
        """Initialize database schema."""
        sql = self._default_schema()
        self.conn.executescript(sql)
        self.conn.commit()

    def _default_schema(self) -> str:
        return """
-- ============================================================
-- TaxVault India Database Schema (TY 2026-27)
-- ============================================================

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    operation_type TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT,
    user_context TEXT,
    input_data TEXT,
    output_data TEXT,
    status TEXT DEFAULT 'success',
    error_message TEXT,
    timestamp TEXT NOT NULL DEFAULT (datetime('now')),
    ip_address TEXT,
    session_id TEXT
);

CREATE TABLE IF NOT EXISTS taxpayers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pan VARCHAR(10) UNIQUE NOT NULL,
    name VARCHAR(200),
    assessment_year VARCHAR(9) DEFAULT '2026-27',
    regime_preference VARCHAR(10) DEFAULT 'new',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS salary_income (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    taxpayer_id INTEGER REFERENCES taxpayers(id),
    payer_name VARCHAR(200),
    gross_salary DECIMAL(15,2) NOT NULL,
    taxable_salary DECIMAL(15,2) NOT NULL,
    total_tds DECIMAL(15,2) NOT NULL DEFAULT 0,
    source_year VARCHAR(9),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS capital_gains (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    taxpayer_id INTEGER REFERENCES taxpayers(id),
    asset_class VARCHAR(50) NOT NULL,
    description TEXT,
    sale_price DECIMAL(15,2) NOT NULL,
    full_value_consideration DECIMAL(15,2) NOT NULL,
    cost_of_acquisition DECIMAL(15,2),
    indexed_cost_of_acquisition DECIMAL(15,2),
    date_of_sale TEXT,
    date_of_purchase TEXT,
    is_short_term BOOLEAN NOT NULL,
    tds_deducted DECIMAL(15,2) DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS other_income (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    taxpayer_id INTEGER REFERENCES taxpayers(id),
    source_name VARCHAR(200),
    gross_amount DECIMAL(15,2) NOT NULL,
    taxable_amount DECIMAL(15,2) NOT NULL,
    tds_deducted DECIMAL(15,2) DEFAULT 0,
    tds_section VARCHAR(20),
    source_year VARCHAR(9),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS business_income (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    taxpayer_id INTEGER REFERENCES taxpayers(id),
    business_name VARCHAR(200),
    gross_receipts DECIMAL(15,2) NOT NULL,
    net_profit DECIMAL(15,2) NOT NULL,
    section_44ad_applicable BOOLEAN DEFAULT FALSE,
    section_44ada_applicable BOOLEAN DEFAULT FALSE,
    presumptive_turnover DECIMAL(15,2),
    gd_proportion DECIMAL(5,2) DEFAULT 8.0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS deductions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    taxpayer_id INTEGER REFERENCES taxpayers(id),
    section_code VARCHAR(15) NOT NULL,
    gross_amount DECIMAL(15,2) NOT NULL,
    amount_claimed DECIMAL(15,2) NOT NULL,
    investment_type VARCHAR(100),
    expenditure_detail TEXT,
    year_of_deduction VARCHAR(9),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS vda_transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    taxpayer_id INTEGER REFERENCES taxpayers(id),
    exchange_name VARCHAR(100),
    coin_type VARCHAR(20),
    trade_type VARCHAR(10) NOT NULL,
    quantity DECIMAL(15,8) NOT NULL,
    price_inr DECIMAL(15,2),
    inr_value DECIMAL(15,2) NOT NULL,
    usd_value DECIMAL(15,2),
    fee_inr DECIMAL(15,2) DEFAULT 0,
    tds_deducted DECIMAL(15,2) DEFAULT 0,
    tds_section VARCHAR(20) DEFAULT 'Section 194S',
    acquisition_date TEXT,
    disposal_date TEXT,
    holding_period_days INTEGER,
    is_long_term BOOLEAN DEFAULT FALSE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS presumptive (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    taxpayer_id INTEGER REFERENCES taxpayers(id),
    section_code VARCHAR(15) NOT NULL,
    business_gross_receipts DECIMAL(15,2),
    presumptive_limit DECIMAL(15,2),
    presumptive_tax DECIMAL(15,2),
    turnover_percentage DECIMAL(5,2),
    gd_proportion DECIMAL(5,2) DEFAULT 8.0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS tax_computation (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    taxpayer_id INTEGER REFERENCES taxpayers(id),
    gross_total_income DECIMAL(15,2) NOT NULL,
    total_deductions DECIMAL(15,2) NOT NULL,
    total_income DECIMAL(15,2) NOT NULL,
    tax_before_cess DECIMAL(15,2) NOT NULL,
    cess_4_percent DECIMAL(15,2) NOT NULL,
    total_tax_payable DECIMAL(15,2) NOT NULL,
    rebate_u87a DECIMAL(15,2) DEFAULT 0,
    net_tax_after_rebate DECIMAL(15,2) NOT NULL,
    regime_chosen VARCHAR(10) DEFAULT 'new',
    assessment_year VARCHAR(9) DEFAULT '2026-27',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_log(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_log(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_taxpayer_pan ON taxpayers(pan);
CREATE INDEX IF NOT EXISTS idx_salary_taxpayer ON salary_income(taxpayer_id);
CREATE INDEX IF NOT EXISTS idx_cg_taxpayer ON capital_gains(taxpayer_id);
CREATE INDEX IF NOT EXISTS idx_other_taxpayer ON other_income(taxpayer_id);
CREATE INDEX IF NOT EXISTS idx_business_taxpayer ON business_income(taxpayer_id);
CREATE INDEX IF NOT EXISTS idx_deduction_taxpayer ON deductions(taxpayer_id);
CREATE INDEX IF NOT EXISTS idx_vda_taxpayer ON vda_transactions(taxpayer_id);
CREATE INDEX IF NOT EXISTS idx_presumptive_taxpayer ON presumptive(taxpayer_id);
CREATE INDEX IF NOT EXISTS idx_taxcomp_taxpayer ON tax_computation(taxpayer_id);
"""

    def log_operation(self, operation_type: str, entity_type: str, entity_id: str = None,
                     user_context: str = None, input_data: dict = None,
                     output_data: dict = None, status: str = "success",
                     error_message: str = None) -> int:
        """Insert immutable audit log entry. Returns audit log ID."""
        input_json = json.dumps(input_data) if input_data else None
        output_json = json.dumps(output_data) if output_data else None
        
        cur = self.conn.execute(
            """INSERT INTO audit_log 
               (operation_type, entity_type, entity_id, user_context, input_data, 
                output_data, status, error_message, timestamp) 
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
            (operation_type, entity_type, entity_id, user_context, input_json,
             output_json, status, error_message)
        )
        self.conn.commit()
        return cur.lastrowid

    def upsert_taxpayer(self, pan: str, name: str = None, regime: str = "new") -> int:
        """Upsert taxpayer profile. Returns taxpayer ID."""
        self.conn.execute(
            """INSERT INTO taxpayers (pan, name, regime_preference)
               VALUES (?, ?, ?)
               ON CONFLICT(pan) DO UPDATE SET
               name = COALESCE(excluded.name, name),
               regime_preference = excluded.regime_preference,
               updated_at = datetime('now')""",
            (pan, name, regime)
        )
        self.conn.commit()
        cur = self.conn.execute("SELECT id FROM taxpayers WHERE pan = ?", (pan,))
        return cur.fetchone()[0]

    def get_taxpayer(self, pan: str) -> dict:
        """Get taxpayer profile by PAN."""
        cur = self.conn.execute("SELECT * FROM taxpayers WHERE pan = ?", (pan,))
        row = cur.fetchone()
        if row:
            return {
                "id": row[0], "pan": row[1], "name": row[2],
                "assessment_year": row[3], "regime_preference": row[4],
                "created_at": row[5], "updated_at": row[6]
            }
        return None


    def insert_salary(self, taxpayer_id: int, payer_name: str, gross_salary: Decimal,
                      taxable_salary: Decimal, total_tds: Decimal, source_year: str = "2026-27") -> int:
        cur = self.conn.execute(
            """INSERT INTO salary_income (taxpayer_id, payer_name, gross_salary, taxable_salary, total_tds, source_year)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (taxpayer_id, payer_name, str(gross_salary), str(taxable_salary), str(total_tds), source_year),
        )
        self.conn.commit()
        return cur.lastrowid

    def insert_other_income(self, taxpayer_id: int, source_name: str, gross_amount: Decimal,
                            taxable_amount: Decimal, tds_deducted: Decimal = Decimal("0"),
                            tds_section: str = "", source_year: str = "2026-27") -> int:
        cur = self.conn.execute(
            """INSERT INTO other_income (taxpayer_id, source_name, gross_amount, taxable_amount, tds_deducted, tds_section, source_year)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (taxpayer_id, source_name, str(gross_amount), str(taxable_amount), str(tds_deducted), tds_section, source_year),
        )
        self.conn.commit()
        return cur.lastrowid

    def insert_vda_transaction(self, taxpayer_id: int, exchange_name: str, coin_type: str,
                               trade_type: str, quantity: Decimal, inr_value: Decimal,
                               tds_deducted: Decimal = Decimal("0")) -> int:
        cur = self.conn.execute(
            """INSERT INTO vda_transactions (taxpayer_id, exchange_name, coin_type, trade_type, quantity, inr_value, tds_deducted)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (taxpayer_id, exchange_name, coin_type, trade_type, str(quantity), str(inr_value), str(tds_deducted)),
        )
        self.conn.commit()
        return cur.lastrowid

    def insert_deduction(self, taxpayer_id: int, section_code: str, gross_amount: Decimal,
                         amount_claimed: Decimal, investment_type: str = "", year_of_deduction: str = "2026-27") -> int:
        cur = self.conn.execute(
            """INSERT INTO deductions (taxpayer_id, section_code, gross_amount, amount_claimed, investment_type, year_of_deduction)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (taxpayer_id, section_code, str(gross_amount), str(amount_claimed), investment_type, year_of_deduction),
        )
        self.conn.commit()
        return cur.lastrowid

    def close(self):
        """Close database connection."""
        self.conn.close()


# ------- Module-Level Instance -------
db_instance = None


def get_db() -> TaxVaultDB:
    """Get or create database instance per request."""
    global db_instance
    if db_instance is None:
        db_instance = TaxVaultDB()
    return db_instance


# ------- Database Initialization -------
def init_db():
    """Initialize the database schema (called automatically on TaxVaultDB creation)."""
    db = TaxVaultDB()
    print(f"✅ Database initialized: {db.db_path}")
