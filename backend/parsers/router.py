"""
TaxVault India - Document Parser Router
======================================
Auto-routing of document formats to appropriate parsers.
Auto-PDF password unlocker: pan.lower() + DDMMYYYY
"""

from typing import Dict, Optional, Any, List
from pathlib import Path
import os

# ------- Supported Extensions -------
PDF_EXT = ".pdf"
CSV_EXT = ".csv"
XLSX_EXT = ".xlsx"
XLS_EXT = ".xls"
JSON_EXT = ".json"

# ------- Password Unlocker -------
def unlock_pdf_with_pan(pdf_path: str, pan: str, dob: Optional[str] = None) -> Optional[bytes]:
    """
    Auto-unlock PDF using PAN + DOB pattern.
    Password format: pan_lowercase + DDMMYYYY (e.g., "aaaab1111a25121990")
    
    Note: In production, use pikepdf with password attempt.
    This is a deterministic pattern based on Income Tax e-filing conventions.
    """
    import pikepdf
    
    try:
        # Construct password: pan in lowercase + DOB DDMMYYYY
        # DOB needs to be extracted from context or PAN structure
        # For PAN AAAA1111A, the DOB digits are embedded: AAAA1111A -> DOB calculation
        # Standard pattern: first 3 chars + last char + DDMMYYYY
        # Actually, the common pattern from the prompt: pan.lower() + DDMMYYYY
        # We'll need the DOB - if not available, try common patterns
        
        pan_clean = pan.lower().strip()
        
        # Build password candidates: real DOB first (DDMMYYYY or YYYY-MM-DD), then fallbacks
        passwords: List[str] = []
        if dob:
            digits = "".join(ch for ch in dob if ch.isdigit())
            if len(digits) == 8:
                # Accept YYYYMMDD -> convert to DDMMYYYY as well
                if dob.strip()[:4].isdigit() and "-" in dob:
                    ddmmyyyy = f"{digits[6:8]}{digits[4:6]}{digits[0:4]}"
                    passwords.append(f"{pan_clean}{ddmmyyyy}")
                else:
                    passwords.append(f"{pan_clean}{digits}")
        passwords.extend([
            f"{pan_clean}",
            f"{pan_clean.upper()}",
        ])
        
        pdf_file = Path(pdf_path)
        if not pdf_file.exists():
            return None
        
        for password in passwords:
            try:
                with pikepdf.open(pdf_file, password=password) as pdf:
                    # Return first page text as proof of unlock
                    text = pdf.pages[0].extract_text() if pdf.pages else ""
                    return text.encode('utf-8') if text else None
            except Exception:
                continue  # Try next password
        
        # All passwords failed
        return None
        
    except ImportError:
        print("⚠️ pikepdf not available - PDF password unlock disabled")
        return None
    except Exception as e:
        print(f"❌ PDF unlock error: {e}")
        return None


# ------- Format Router -------

def detect_file_format(file_path: str) -> str:
    """
    Detect the format of an uploaded document.
    Returns: 'pdf', 'csv', 'xlsx', 'xls', or 'unknown'
    """
    ext = Path(file_path).suffix.lower()
    format_map = {
        PDF_EXT: "pdf",
        CSV_EXT: "csv",
        XLSX_EXT: "xlsx",
        XLS_EXT: "xls",
        JSON_EXT: "json",
    }
    return format_map.get(ext, "unknown")


def get_parser_for_format(format_type: str) -> str:
    """
    Return the module name responsible for parsing this format.
    """
    parser_map = {
        "pdf": "tax_docs",
        "csv": "bank_statements", 
        "xlsx": "bank_statements",
        "xls": "bank_statements",
    }
    return parser_map.get(format_type, "unknown")


# ------- Document Type Detection -------

def detect_document_type(file_path: str, content_hint: str = "") -> str:
    """
    Detect the type of tax document.
    Returns one of: 'form16', 'ais', 'tis', '26as', 'bank_statement', 'crypto',
                    'deductions', 'unknown'
    """
    import json
    import pikepdf

    path_obj = Path(file_path)
    ext = path_obj.suffix.lower()
    text_hint = f"{content_hint} {path_obj.name}".lower()

    # Check PDF content first
    if ext == ".pdf":
        try:
            with pikepdf.open(file_path) as pdf:
                if pdf.pages:
                    first_text = (pdf.pages[0].extract_text() or "").lower()
                    if "part a" in first_text or "form 16" in first_text or "form16" in first_text:
                        return "form16"
                    if "26as" in first_text:
                        return "26as"
        except Exception:
            pass
        if any(k in text_hint for k in ["salary_slip", "salary slip", "payslip", "pay_slip", "pay slip"]):
            return "salary_slip"
        if "form16" in text_hint or "form 16" in text_hint or "form_16" in text_hint:
            return "form16"
        if "26as" in text_hint:
            return "26as"
        return "form16"

    # JSON detection (inspect keys + filename hint)
    if ext == ".json":
        raw = ""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            raw = json.dumps(data).lower()
        except Exception:
            pass
        if "prefill" in text_hint or "pre-fill" in text_hint or "personalinfo" in raw or "formitd" in raw:
            return "itd_prefill"
        if "ais" in text_hint or "annualinformation" in text_hint or "annualinformation" in raw or "ais_" in raw:
            return "ais"
        if "deduction" in text_hint or any(k in raw for k in ["80c", "80d", "section80"]):
            return "deductions"
        if "tis" in text_hint or "taxpayer information summary" in raw:
            return "tis"
        return "unknown"

    # CSV / Excel detection (check crypto BEFORE generic bank statement)
    if ext in [".csv", ".xlsx", ".xls"]:
        columns = ""
        try:
            import pandas as pd
            df = pd.read_csv(file_path, nrows=5) if ext == ".csv" else pd.read_excel(file_path, nrows=5)
            columns = " ".join(str(c).lower() for c in df.columns)
        except Exception:
            pass
        if any(k in text_hint for k in ["salary_slip", "salary slip", "payslip", "pay_slip", "pay slip"]) or (
            "basic" in columns and ("hra" in columns or "tds" in columns or "pf" in columns)
        ):
            return "salary_slip"
        if any(k in text_hint for k in ["zerodha", "groww", "upstox", "capital_gain", "cg_statement", "pnl", "p&l"]) or (
            any(k in columns for k in ["isin", "symbol", "scrip"]) and any(k in columns for k in ["buy", "sell", "profit", "pnl", "gain"])
        ):
            return "broker_cg"
        if any(k in text_hint for k in ["crypto", "vda", "coin", "wazirx", "coindcx", "binance"]) or any(
            k in columns for k in ["coin", "exchange", "btc", "eth", "crypto", "vda", "token"]
        ):
            return "crypto"
        return "bank_statement"

    return "unknown"


# ------- Export -------

__all__ = [
    "detect_file_format",
    "get_parser_for_format", 
    "detect_document_type",
    "unlock_pdf_with_pan",
    "PDF_EXT",
    "CSV_EXT",
]
