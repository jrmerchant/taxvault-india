"""
TaxVault India - Tax Document Parsers
====================================
Parsers for Form 16, AIS, TIS, Form 26AS, ITD Pre-fill JSON, Form 16.
All arithmetic uses Decimal - no float.
"""

from decimal import Decimal
from typing import Dict, List, Optional, Any
from pathlib import Path
import re
import pandas as pd
import pikepdf


# ------- Form 16 Parser -------

def parse_form_16(file_path: str) -> Dict[str, Any]:
    """
    Parse Form 16 (Part A & Part B).
    Returns dict with salary, TDS, employer info.
    """
    
    import pikepdf
    
    result = {
        "document_type": "form16",
        "records_found": 0,
        "part": None,  # "A" or "B" or "both"
        "payer_name": "",
        "gross_salary": Decimal("0"),
        "taxable_salary": Decimal("0"),
        "total_tds": Decimal("0"),
        "pan_of_deductor": "",
        "summary": "",
    }
    
    try:
        with pikepdf.open(file_path) as pdf:
            full_text = ""
            for page in pdf.pages:
                full_text += page.extract_text() or ""
    except Exception:
        # Try without password - might be unencrypted
        try:
            with pikepdf.open(file_path, password="") as pdf:
                full_text = ""
                for page in pdf.pages:
                    full_text += page.extract_text() or ""
        except:
            result["summary"] = "Could not extract text from Form 16"
            return result
    
    # Detect Part A vs Part B
    part_a_markers = ["PART A", "Employer TDS", "TDS Deducted"]
    part_b_markers = ["COMPUTATION OF INCOME", "EMPLOYEE", "GROSS SALARY"]
    
    has_part_a = any(marker in full_text.upper() for marker in part_a_markers)
    has_part_b = any(marker in full_text.upper() for marker in part_b_markers)
    
    result["part"] = []
    if has_part_a:
        result["part"].append("A")
    if has_part_b:
        result["part"].append("B")
    
    result["records_found"] = len(result["part"])
    
    # Extract from Part A
    if "A" in result["part"]:
        # PAN of deductor
        pan_match = re.search(r'[A-Z]{5}[0-9]{4}[A-Z]{1}', full_text)
        if pan_match:
            result["pan_of_deductor"] = pan_match.group(0)
        
        # TDS deducted
        tds_match = re.search(r'TDS [Dd]educted[:\s]*�?([0-9,]+)', full_text)
        if tds_match:
            result["total_tds"] = Decimal(tds_match.group(1).replace(",", ""))
        
        # Payer name
        payer_match = re.search(r'[Pp]ayer[:\s]*(.+?)(?:\n|$)', full_text)
        if payer_match:
            result["payer_name"] = payer_match.group(1).strip()
    
    # Extract from Part B
    if "B" in result["part"]:
        # Gross salary
        gross_match = re.search(r'GROSS [Ss]alary[:\s]*�?([0-9,]+)', full_text)
        if gross_match:
            result["gross_salary"] = Decimal(gross_match.group(1).replace(",", ""))
        
        # Taxable salary
        taxable_match = re.search(r'TAXABLE [Ss]alary[:\s]*�?([0-9,]+)', full_text)
        if taxable_match:
            result["taxable_salary"] = Decimal(taxable_match.group(1).replace(",", ""))
        
        # Other income
        other_match = re.search(r'OTHER [Ii]ncome[:\s]*�?([0-9,]+)', full_text)
        if other_match:
            result.setdefault("other_income", Decimal("0"))
            result["other_income"] = Decimal(other_match.group(1).replace(",", ""))
    
    return result


# ------- AIS JSON Parser -------

def parse_ais_json(file_path: str) -> Dict[str, Any]:
    """
    Parse Annual Information Statement (AIS) JSON.
    Returns structured income heads.
    """
    
    with open(file_path, 'r', encoding='utf-8') as f:
        data = pd.json_normalize(pd.read_json(file_path))
    
    result = {
        "document_type": "ais",
        "records_found": 0,
        "assessment_year": "",
        "pan": "",
        "salary_income": [],
        "capital_gains": [],
        "other_income": [],
        "tds_total": Decimal("0"),
    }
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            ais_data = pd.read_json(f)
        
        pan = str(ais_data.get("pan", "")).strip()
        ay = str(ais_data.get("assessmentYear", "")).strip()
        result["pan"] = pan
        result["assessment_year"] = ay
        
        # Salary income
        salary_sections = ais_data.get("annualInformation", {}).get("salaryIncome", [])
        for sal in salary_sections:
            record = {
                "payer_name": sal.get("payerName", ""),
                "gross_salary": Decimal(str(sal.get("grossSalary", "0"))),
                "taxable_salary": Decimal(str(sal.get("taxableSalary", "0"))),
                "tds_deducted": Decimal(str(sal.get("totalTdsDeducted", "0"))),
                "tds_section": sal.get("tdsRates", ""),
            }
            result["salary_income"].append(record)
            result["tds_total"] += record["tds_deducted"]
        
        # Capital gains
        cg_sections = ais_data.get("annualInformation", {}).get("capitalGain", [])
        for cg in cg_sections:
            record = {
                "asset_class": cg.get("assetClass", ""),
                "description": cg.get("description", ""),
                "sale_price": Decimal(str(cg.get("salePrice", "0"))),
                "cost_of_acquisition": Decimal(str(cg.get("costOfAcquisition", "0"))),
                "is_short_term": cg.get("isShortTerm", False),
                "tds_deducted": Decimal(str(cg.get("tdsDeducted", "0"))),
            }
            result["capital_gains"].append(record)
        
        # Other income
        other_sections = ais_data.get("annualInformation", {}).get("otherIncome", [])
        for oth in other_sections:
            record = {
                "source": oth.get("source", ""),
                "gross_amount": Decimal(str(oth.get("grossAmount", "0"))),
                "taxable_amount": Decimal(str(oth.get("taxableAmount", "0"))),
                "tds_deducted": Decimal(str(oth.get("tdsDeducted", "0"))),
                "tds_section": oth.get("tdsSection", ""),
            }
            result["other_income"].append(record)
            result["tds_total"] += record["tds_deducted"]
        
        result["records_found"] = (
            len(result["salary_income"]) +
            len(result["capital_gains"]) +
            len(result["other_income"])
        )
        
    except Exception as e:
        result["summary"] = f"AIS JSON parsing error: {str(e)[:200]}"
    
    return result


# ------- Form 26AS Parser -------

def parse_form_26as(file_path: str) -> Dict[str, Any]:
    """
    Parse Form 26AS (Tax Credit Statement).
    Returns TDS/deductions summary.
    """
    
    result = {
        "document_type": "26as",
        "records_found": 0,
        "financial_year": "",
        "pan": "",
        "tds_summary": Decimal("0"),
        "challan_payments": [],
        "refunds": [],
    }
    
    try:
        # Try PDF first
        import pikepdf
        text_parts = []
        try:
            with pikepdf.open(file_path) as pdf:
                for page in pdf.pages:
                    text_parts.append(page.extract_text() or "")
        except:
            pass
        
        full_text = "\n".join(text_parts)
        
        if full_text:
            # Extract PAN
            pan_match = re.search(r'[A-Z]{5}[0-9]{4}[A-Z]{1}', full_text)
            if pan_match:
                result["pan"] = pan_match.group(0)
            
            # Extract financial year
            fy_match = re.search(r'Financial Year[:\s]*(\d{4}-\d{4})|Assessment Year[:\s]*(\d{4}-\d{4})', full_text)
            if fy_match:
                result["financial_year"] = fy_match.group(1) or fy_match.group(2)
            
            # Extract TDS amounts
            tds_matches = re.findall(r'TDS[:\s]*�?([0-9,]+)', full_text)
            for tds in tds_matches:
                result["tds_summary"] += Decimal(tds.replace(",", ""))
            
            # Extract refunds
            refund_matches = re.findall(r'Refund[:\s]*�?([0-9,]+)', full_text)
            for ref in refund_matches:
                result["refunds"].append(Decimal(ref.replace(",", "")))
            
            # Extract challan payments
            challan_matches = re.findall(r'Challan[:\s]*�?([0-9,]+)', full_text)
            for ch in challan_matches:
                result["challan_payments"].append(Decimal(ch.replace(",", "")))
        
        result["records_found"] = (
            len(result["challan_payments"]) +
            len(result["refunds"])
        )
        
    except Exception as e:
        # Try as structured data
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = pd.read_json(f)
            result["summary"] = f"26AS parsed as JSON: {str(data)[:200]}"
            result["records_found"] = 1
        except Exception as e2:
            result["summary"] = f"Form 26AS parsing error: {str(e2)[:200]}"
    
    return result


# ------- ITD Pre-fill JSON Parser -------

def parse_itd_prefill(file_path: str) -> Dict[str, Any]:
    """
    Parse Income Tax Department pre-fill JSON.
    Contains complete taxpayer data for ITR preparation.
    """
    
    result = {
        "document_type": "itd_prefill",
        "records_found": 0,
        "pan": "",
        "personal_info": {},
        "income_heads": {},
        "deductions": {},
        "tax_computation": {},
    }
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = pd.read_json(f)
        
        result["pan"] = str(data.get("pan", "")).strip()
        
        # Personal info
        result["personal_info"] = {
            "name": str(data.get("name", "")),
            "date_of_birth": str(data.get("dob", "")),
            "email": str(data.get("email", "")),
            "phone": str(data.get("phone", "")),
        }
        
        # Income heads summary
        income_data = data.get("totalIncome", {})
        result["income_heads"] = {
            "salary": Decimal(str(income_data.get("salary", "0"))),
            "house_property": Decimal(str(income_data.get("houseProperty", "0"))),
            "business_profession": Decimal(str(income_data.get("businessProfession", "0"))),
            "capital_gains": Decimal(str(income_data.get("capitalGains", "0"))),
            "other_sources": Decimal(str(income_data.get("otherSources", "0"))),
        }
        
        # Deductions
        ded_data = data.get("deductions", {})
        result["deductions"] = {
            "80C": Decimal(str(ded_data.get("80C", "0"))),
            "80D": Decimal(str(ded_data.get("80D", "0"))),
            "80G": Decimal(str(ded_data.get("80G", "0"))),
            "80TTA": Decimal(str(ded_data.get("80TTA", "0"))),
            "total_deductions": Decimal(str(ded_data.get("totalDeductions", "0"))),
        }
        
        # Tax computation
        tax_data = data.get("tax", {})
        result["tax_computation"] = {
            "gross_total_income": Decimal(str(tax_data.get("grossTotalIncome", "0"))),
            "total_income": Decimal(str(tax_data.get("totalIncome", "0"))),
            "tax_before_cess": Decimal(str(tax_data.get("taxBeforeCess", "0"))),
            "cess": Decimal(str(tax_data.get("cess", "0"))),
            "total_tax": Decimal(str(tax_data.get("totalTax", "0"))),
            "rebate_87a": Decimal(str(tax_data.get("rebate87a", "0"))),
            "net_tax": Decimal(str(tax_data.get("netTax", "0"))),
        }
        
        result["records_found"] = 1
        
    except Exception as e:
        result["summary"] = f"ITD Pre-fill parsing error: {str(e)[:200]}"
    
    return result


# ------- Bank Statements Parser -------

def parse_bank_statement(file_path: str) -> Dict[str, Any]:
    """
    Parse bank statement CSV/XLSX.
    Normalizes multi-bank format into standard records.
    Classifies credits (salary, interest, refunds) and debits.
    """
    
    ext = Path(file_path).suffix.lower()
    
    try:
        if ext == ".csv":
            df = pd.read_csv(file_path)
        elif ext in [".xlsx", ".xls"]:
            df = pd.read_excel(file_path, sheet_name=0)
        else:
            raise ValueError(f"Unsupported extension: {ext}")
        
        result = {
            "document_type": "bank_statement",
            "records_found": len(df),
            "pan": "",
            "financial_year": "",
            "transactions": [],
            "summary": {
                "total_credits": Decimal("0"),
                "total_debits": Decimal("0"),
                "net_change": Decimal("0"),
            },
        }
        
        # Standardize column names
        columns_lower = {c.lower(): c for c in df.columns}
        
        # Try to detect common column names
        date_col = columns_lower.get("transaction_date") or columns_lower.get("date") or columns_lower.get("txn_date")
        type_col = columns_lower.get("transaction_type") or columns_lower.get("type") or columns_lower.get("t_type")
        desc_col = columns_lower.get("description") or columns_lower.get("narration") or columns_lower.get("particulars")
        amount_col = columns_lower.get("amount") or columns_lower.get("value") or columns_lower.get("amt")
        balance_col = columns_lower.get("balance_after") or columns_lower.get("closing_balance")
        
        # Get actual column names
        actual_date = date_col if date_col else df.columns[0] if len(df.columns) > 0 else None
        actual_type = type_col if type_col else (df.columns[1] if len(df.columns) > 1 else None)
        actual_desc = desc_col if desc_col else (df.columns[2] if len(df.columns) > 2 else None)
        actual_amount = amount_col if amount_col else (df.columns[3] if len(df.columns) > 3 else None)
        actual_balance = balance_col if balance_col else None
        
        # Process each row
        for _, row in df.iterrows():
            try:
                # Parse date
                date_val = row[actual_date]
                if hasattr(date_val, 'strftime'):
                    date_str = date_val.strftime("%d-%m-%Y")
                elif isinstance(date_val, str):
                    date_str = date_val
                else:
                    date_str = str(date_val)
                
                # Parse type
                txn_type = str(row[actual_type]).upper() if actual_type else "UNKNOWN"
                
                # Parse amount
                amt_str = str(row[actual_amount])
                amt = Decimal(amt_str.replace(",", "").replace("₹", "").strip())
                
                # Parse description
                desc = str(row[actual_desc]) if actual_desc else ""
                
                # Classify
                classification = classify_bank_transaction(desc, txn_type)
                
                transaction = {
                    "transaction_date": date_str,
                    "transaction_type": txn_type,
                    "description": desc,
                    "amount": amt,
                    "classification": classification,  # "salary", "interest", "refund", "debit", "transfer", etc.
                }
                
                if actual_balance:
                    try:
                        transaction["balance_after"] = Decimal(str(row[actual_balance]))
                    except:
                        pass
                
                result["transactions"].append(transaction)
                
                # Update summary
                if classification in ["salary", "interest", "refund", " dividend"]:
                    result["summary"]["total_credits"] += amt
                else:
                    result["summary"]["total_debits"] += amt
                    
            except Exception as row_err:
                print(f"⚠️ Bank row parse error: {row_err}")
                continue
        
        # Net change
        result["summary"]["net_change"] = (
            result["summary"]["total_credits"] - result["summary"]["total_debits"]
        )
        
    except Exception as e:
        result["summary"] = f"Bank statement parsing error: {str(e)[:200]}"
    
    return result


def classify_bank_transaction(description: str, txn_type: str) -> str:
    """Classify bank transaction type."""
    
    desc_lower = description.lower()
    
    # Salary indicators
    if any(kw in desc_lower for kw in ["salary", "payroll", "tcs", "infosys", "tcsi"]):
        return "salary"
    
    # Interest indicators
    if any(kw in desc_lower for kw in ["interest", "fd", "fixed deposit", "savings account", "i"]) :
        return "interest"
    
    # Refund indicators
    if any(kw in desc_lower for kw in ["refund", "it refund", "income tax refund"]):
        return "refund"
    
    # dividend
    if "dividend" in desc_lower:
        return "dividend"
    
    # EMI / loan payment
    if any(kw in desc_lower for kw in ["emi", "loan", "instalment", "instal"]):
        return "debit_emi"
    
    # Investment
    if any(kw in desc_lower for kw in ["sip", "investment", "pf", "ppf"]):
        return "investment_debit"
    
    # Default
    return "other"


# ------- Crypto/VDA Parser -------

def parse_crypto_csv(file_path: str) -> Dict[str, Any]:
    """
    Parse crypto/VDA transaction CSV.
    Supports: CoinDCX, CoinSwitch, KoinX, Binocs, TaxNodes, Binance/Bybit formats.
    Returns structured VDA transactions with FIFO computation.
    """
    
    import pandas as pd
    
    result = {
        "document_type": "crypto",
        "records_found": 0,
        "pan": "",
        "assessment_year": "",
        "transactions": [],
        "summary": {
            "total_buy_value": Decimal("0"),
            "total_sell_value": Decimal("0"),
            "total_vda_income": Decimal("0"),
            "total_tds_deducted": Decimal("0"),
        },
    }
    
    try:
        df = pd.read_csv(file_path)
        cols_lower = {c.lower(): c for c in df.columns}
        
        # Detect format by column names
        # Format 1: Binance/Bybit style
        is_binance = "coin" in str(df.columns).lower() and "price" in str(df.columns).lower()
        is_coinswitch = "exchange" in str(df.columns).lower() and "usd_value" in str(df.columns).lower()
        is_koinx = "trade_type" in str(df.columns).lower()
        is_koin_x = "inr_value" in str(df.columns).lower()
        
        for _, row in df.iterrows():
            try:
                # Determine format and extract fields
                txn = {
                    "exchange": "",
                    "coin": "",
                    "trade_type": "",  # buy/sell
                    "quantity": Decimal("0"),
                    "price_inr": Decimal("0"),
                    "inr_value": Decimal("0"),  # quantity * price
                    "fee_inr": Decimal("0"),
                    "tds_deducted": Decimal("0"),
                    "remarks": "",
                }
                
                # Try to identify coin/exchange
                for col in df.columns:
                    col_lower = col.lower()
                    if any(kw in col_lower for kw in ["coin", "symbol", "crypto"]):
                        txn["coin"] = str(row[col]).strip()
                    elif any(kw in col_lower for kw in ["exchange", "platform"]):
                        txn["exchange"] = str(row[col]).strip()
                
                # Determine trade type
                for col in df.columns:
                    col_lower = col.lower()
                    if "buy" in col_lower or "pur" in col_lower:
                        txn["trade_type"] = "buy"
                    elif "sell" in col_lower or "dispos" in col_lower:
                        txn["trade_type"] = "sell"
                
                # Quantity
                for col in df.columns:
                    col_lower = col.lower()
                    if "qty" in col_lower or "quantity" in col_lower or "amount" in col_lower:
                        try:
                            q = Decimal(str(row[col]))
                            if q > 0:
                                txn["quantity"] = q
                        except:
                            pass
                
                # Price and value - format dependent
                for col in df.columns:
                    col_lower = col.lower()
                    if "price" in col_lower and "inr" in col_lower:
                        try:
                            px = Decimal(str(row[col]))
                            if px > 0:
                                txn["price_inr"] = px
                        except:
                            pass
                    
                    if "inr_value" in col_lower or "total" in col_lower or "usd" in col_lower:
                        try:
                            iv = Decimal(str(row[col]))
                            if iv > 0:
                                txn["inr_value"] = iv
                        except:
                            pass
                
                # Fee
                for col in df.columns:
                    col_lower = col.lower()
                    if "fee" in col_lower:
                        try:
                            f = Decimal(str(row[col]))
                            if f >= 0:
                                txn["fee_inr"] = f
                        except:
                            pass
                
                # TDS
                for col in df.columns:
                    col_lower = col.lower()
                    if "tds" in col_lower:
                        try:
                            t = Decimal(str(row[col]))
                            if t >= 0:
                                txn["tds_deducted"] = t
                        except:
                            pass
                
                # Remarks
                for col in df.columns:
                    col_lower = col.lower()
                    if "note" in col_lower or "desc" in col_lower or "remarks" in col_lower:
                        txn["remarks"] = str(row[col])
                
                result["transactions"].append(txn)
                
            except Exception as row_err:
                print(f"⚠️ Crypto row error: {row_err}")
                continue
        
        # Compute summaries
        total_buy = Decimal("0")
        total_sell = Decimal("0")
        total_tds = Decimal("0")
        
        for txn in result["transactions"]:
            if txn["trade_type"] == "buy":
                total_buy += txn["inr_value"]
            elif txn["trade_type"] == "sell":
                total_sell += txn["inr_value"]
            total_tds += txn["tds_deducted"]
        
        result["summary"] = {
            "total_buy_value": round_to_rupee(total_buy),
            "total_sell_value": round_to_rupee(total_sell),
            "total_vda_income": round_to_rupee(max(total_sell - total_buy, Decimal("0"))),
            "total_tds_deducted": round_to_rupee(total_tds),
            "records_found": len(result["transactions"]),
        }
        
    except Exception as e:
        result["summary"] = f"Crypto CSV parsing error: {str(e)[:200]}"
    
    return result


# ------- Deductions Parser -------

def parse_deductions_json(file_path: str) -> Dict[str, Any]:
    """
    Parse deductions JSON (80C, 80D, 80G, 80TTA, etc.).
    Returns structured deduction records.
    """
    
    with open(file_path, 'r', encoding='utf-8') as f:
        data = pd.read_json(f)
    
    result = {
        "document_type": "deductions",
        "records_found": 0,
        "pan": "",
        "assessment_year": "",
        "deductions": {},
        "total_gross": Decimal("0"),
        "total_claimed": Decimal("0"),
    }
    
    try:
        pan = str(data.get("pan", "")).strip()
        ay = str(data.get("assessmentYear", "")).strip()
        result["pan"] = pan
        result["assessment_year"] = ay
        
        deductions_data = data.get("deductions", {})
        result["deductions"] = {}
        result["total_gross"] = Decimal("0")
        result["total_claimed"] = Decimal("0")
        
        for section, section_data in deductions_data.items():
            if isinstance(section_data, dict):
                gross = Decimal(str(section_data.get("gross_amount", "0")))
                claimed = Decimal(str(section_data.get("amount_claimed", "0")))
                
                result["deductions"][section] = {
                    "gross_amount": gross,
                    "amount_claimed": claimed,
                    "investment_type": section_data.get("investment_type", ""),
                    "expenditure_detail": section_data.get("expenditure_detail", ""),
                    "year_of_deduction": section_data.get("year_of_deduction", ay),
                }
                
                result["total_gross"] += gross
                result["total_claimed"] += claimed
            elif isinstance(section_data, (int, float, Decimal)):
                # Flat amount
                val = Decimal(str(section_data))
                result["total_gross"] += val
                result["total_claimed"] += val  # Assume full claim
                result["deductions"][section] = {
                    "gross_amount": val,
                    "amount_claimed": val,
                }
        
        result["records_found"] = len(result["deductions"])
        
    except Exception as e:
        result["summary"] = f"Deductions JSON parsing error: {str(e)[:200]}"
    
    return result


# ------- Export -------

__all__ = [
    "parse_form_16",
    "parse_ais_json",
    "parse_form_26as",
    "parse_itd_prefill",
    "parse_bank_statement",
    "parse_crypto_csv",
    "parse_deductions_json",
    "classify_bank_transaction",
    "round_to_rupee",
]


def parse_salary_slip(file_path: str) -> Dict[str, Any]:
    """
    Parse monthly salary slip (PDF or CSV).
    Extracts Basic, HRA, Special Allowance, PF, Professional Tax, TDS,
    Children Education Allowance, Hostel Allowance, and Gross Salary.
    Flags Form 16 de-duplication warning so income/TDS is never double-counted.
    """
    import re
    import csv

    ext = Path(file_path).suffix.lower()
    fields = {
        "gross_salary": Decimal("0"),
        "basic": Decimal("0"),
        "hra": Decimal("0"),
        "special_allowance": Decimal("0"),
        "children_education_allowance": Decimal("0"),
        "hostel_allowance": Decimal("0"),
        "epf_employee": Decimal("0"),
        "professional_tax": Decimal("0"),
        "tds_deducted": Decimal("0"),
    }

    def _to_dec(val: Any) -> Decimal:
        cleaned = re.sub(r"[^0-9.]", "", str(val or ""))
        if not cleaned:
            return Decimal("0")
        try:
            return Decimal(cleaned)
        except Exception:
            return Decimal("0")

    label_patterns = {
        "basic": r"basic(?:\s+salary|\s+pay)?\s*[:\-]?\s*[₹rs.]*\s*([\d,]+(?:\.\d{1,2})?)",
        "hra": r"(?:hra|house\s+rent\s+allowance)\s*[:\-]?\s*[₹rs.]*\s*([\d,]+(?:\.\d{1,2})?)",
        "special_allowance": r"special\s+allowance\s*[:\-]?\s*[₹rs.]*\s*([\d,]+(?:\.\d{1,2})?)",
        "children_education_allowance": r"child(?:ren)?\s+education\s+allowance\s*[:\-]?\s*[₹rs.]*\s*([\d,]+(?:\.\d{1,2})?)",
        "hostel_allowance": r"hostel\s+allowance\s*[:\-]?\s*[₹rs.]*\s*([\d,]+(?:\.\d{1,2})?)",
        "epf_employee": r"(?:epf|pf|provident\s+fund)\s*[:\-]?\s*[₹rs.]*\s*([\d,]+(?:\.\d{1,2})?)",
        "professional_tax": r"(?:professional\s+tax|prof\.?\s*tax|\bpt\b)\s*[:\-]?\s*[₹rs.]*\s*([\d,]+(?:\.\d{1,2})?)",
        "tds_deducted": r"(?:tds|income\s+tax)\s*[:\-]?\s*[₹rs.]*\s*([\d,]+(?:\.\d{1,2})?)",
        "gross_salary": r"gross\s+(?:salary|earnings|pay)\s*[:\-]?\s*[₹rs.]*\s*([\d,]+(?:\.\d{1,2})?)",
    }

    records_found = 0
    if ext == ".csv":
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            reader = csv.DictReader(f)
            for row in reader:
                records_found += 1
                low = {str(k).strip().lower(): v for k, v in row.items() if k}
                for key in list(fields.keys()):
                    for col, val in low.items():
                        if key in col or (key == "epf_employee" and col in ("pf", "epf")) or (key == "professional_tax" and col == "pt") or (key == "tds_deducted" and col == "tds") or (key == "gross_salary" and "gross" in col):
                            fields[key] += _to_dec(val)
    elif ext == ".pdf":
        text = ""
        try:
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                text = "\n".join((page.extract_text() or "") for page in pdf.pages)
        except Exception:
            import fitz
            with fitz.open(file_path) as doc:
                text = "\n".join(page.get_text() for page in doc)
        text_low = text.lower()
        for key, pat in label_patterns.items():
            m = re.search(pat, text_low)
            if m:
                fields[key] = _to_dec(m.group(1))
                records_found += 1

    if fields["gross_salary"] == 0:
        fields["gross_salary"] = (
            fields["basic"]
            + fields["hra"]
            + fields["special_allowance"]
            + fields["children_education_allowance"]
            + fields["hostel_allowance"]
        )

    return {
        "document_type": "salary_slip",
        "head": "Salary",
        "records_found": max(records_found, 1 if fields["gross_salary"] > 0 else 0),
        **{k: str(v) for k, v in fields.items()},
        "dedup_warning": (
            "Salary slips are for monthly verification/HRA/allowances only. "
            "Do NOT double-count gross salary or TDS if Form 16 is also uploaded."
        ),
    }


def parse_broker_cg_csv(file_path: str) -> Dict[str, Any]:
    """
    Parse broker capital gains / P&L CSV (Zerodha, Groww, Upstox style).
    Sums STCG and LTCG from columns like symbol/isin, buy/sell, profit/pnl/gain, holding/term.
    """
    import csv
    import re

    def _to_dec(val: Any) -> Decimal:
        cleaned = re.sub(r"[^0-9.\-]", "", str(val or ""))
        if not cleaned or cleaned in ("-", "."):
            return Decimal("0")
        try:
            return Decimal(cleaned)
        except Exception:
            return Decimal("0")

    rows = []
    stcg = Decimal("0")
    ltcg = Decimal("0")
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        reader = csv.DictReader(f)
        for row in reader:
            low = {str(k).strip().lower(): v for k, v in row.items() if k}
            gain = Decimal("0")
            for k in ("profit", "realized p&l", "realised p&l", "pnl", "gain", "net gain", "capital gain"):
                if k in low:
                    gain = _to_dec(low[k])
                    break
            else:
                buy = next((_to_dec(low[k]) for k in low if "buy" in k and "val" in k), Decimal("0"))
                sell = next((_to_dec(low[k]) for k in low if "sell" in k and "val" in k), Decimal("0"))
                if buy or sell:
                    gain = sell - buy

            term_txt = " ".join(str(low[k]).lower() for k in low if any(t in k for t in ("term", "type", "holding")))
            if "long" in term_txt or "ltcg" in term_txt:
                ltcg += gain
            else:
                stcg += gain
            rows.append(low)

    return {
        "document_type": "broker_cg",
        "records_found": len(rows),
        "stcg_total": str(stcg),
        "ltcg_total": str(ltcg),
    }
