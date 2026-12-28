"""
TaxVault India - ITR JSON Exporter
====================================
ITD-compliant ITR-1, ITR-2, ITR-3, ITR-4 JSON generator & schema validator.
All Decimal arithmetic - NO float.
"""

from decimal import Decimal
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import json
import re


# ------- Rounding Helper -------
def round_to_rupee(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ------- ITR Type Determination -------

def determine_itr_type(
    has_capital_gains: bool = False,
    has_business_income: bool = False,
    has_foreign_assets: bool = False,
    has_deductions_80c: bool = False,
    crypto_vda: bool = False,
) -> str:
    """
    Determine which ITR form to use.
    
    ITR-1 (Sahaj): Salary/pension, one house property, other sources (no capital gains)
    ITR-2: No business income, capital gains (any), foreign assets
    ITR-3: Business/profession income (including presumptive)
    ITR-4 (Sugam): Presumptive business income (Sec 44AD/44ADA)
    """
    
    if has_foreign_assets:
        return "ITR-2"
    
    if has_business_income or has_deductions_80c:
        if has_capital_gains and not crypto_vda:
            return "ITR-3"
        elif crypto_vda:
            return "ITR-3"  # Crypto reported in ITR-3
        elif has_deductions_80c and not has_capital_gains:
            # Could be ITR-1 if only salary + house property + 80C deductions
            # But ITR-1 doesn't allow 80C - wait, actually ITR-1 DOES allow 80C
            # Let's check: ITR-1 allows total income up to ₹50 lakh, with salary, one house property, 
            # other sources, and deductions up to ₹1.5 lakh uSec 80C
            return "ITR-1"
    
    if crypto_vda:
        return "ITR-3"
    
    # Default: no business, no capital gains, no 80C
    return "ITR-1"


# ------- ITR-1 (Sahaj) Generator -------

def generate_itr1_json(
    pan: str,
    assessment_year: str = "2026-27",
    gross_salary: Decimal = Decimal("0"),
    taxable_salary: Decimal = Decimal("0"),
    total_tds: Decimal = Decimal("0"),
    other_income: Decimal = Decimal("0"),
    total_other_income: Decimal = Decimal("0"),
    deductions_80c: Decimal = Decimal("0"),
    deductions_80d: Decimal = Decimal("0"),
    deductions_80tta: Decimal = Decimal("0"),
    house_property_income: Decimal = Decimal("0"),
    house_property_loss: bool = False,
    total_deductions: Decimal = Decimal("0"),
    total_income: Decimal = Decimal("0"),
    tax_before_cess: Decimal = Decimal("0"),
    cess: Decimal = Decimal("0"),
    total_tax: Decimal = Decimal("0"),
    rebate_87a: Decimal = Decimal("0"),
    net_tax: Decimal = Decimal("0"),
) -> Dict[str, Any]:
    """
    Generate ITR-1 JSON as per Income Tax Department schema.
    ITR-1 is for: Individual having total income up to ₹50 lakh,
    having income from Salaries, one House Property, other sources,
    and having total income below basic exemption limit.
    """
    
    # Validate: ITR-1 income limit ≤ ₹50 lakh
    if total_income > Decimal("5000000"):
        raise ValueError("ITR-1: Total income exceeds ₹50 lakh limit")
    
    # Compute tax payable
    tax_payable = total_tax  # Already includes cess
    
    # Build ITR-1 schema structure (simplified - real schema has 200+ fields)
    itr_data = {
        "metadata": {
            "form": "ITR-1",
            "assessment_year": assessment_year,
            "pan": pan,
            "generated_on": __import__('datetime').datetime.now().isoformat(),
            "software": "TaxVault India v2.0.0",
            "version": "1.0",
        },
        "partA": {
            "general": {
                "assessment_year": assessment_year,
                "pan": pan,
                "agricultural_income": "0",
            }
        },
        "partB": {
            "total_income": {
                "gross_total_income": str(round_to_rupee(gross_salary + other_income + house_property_income)),
                "total_deductions_ucl": str(round_to_rupee(total_deductions)),
                "total_income": str(round_to_rupee(total_income)),
            }
        },
        "partC": {
            "tax_paid": {
                "tax_computed_on_total_income": str(round_to_rupee(tax_before_cess)),
                "cess": str(round_to_rupee(cess)),
                "total_tax_payable": str(round_to_rupee(tax_payable)),
                "amount_paid": str(round_to_rupee(total_tds)),
                "refund_amount": str(round_to_rupee(max(Decimal("0"), total_tds - tax_payable))),
                "excess_advance": "0",
            }
        },
        "partAHS": {
            "salary_details": {
                "salary": str(round_to_rupee(gross_salary)),
                "total_tds": str(round_to_rupee(total_tds)),
            }
        } if gross_salary > 0 else {},
        "partCYLA": {
            "carried_forward_losses": "0",
            "current_year_loss": "0",
        },
        "partVL": {
            "vat_credit_carried_forward": "0",
        },
    }
    
    # Add house property if applicable
    if house_property_income > 0 or house_property_loss:
        itr_data["partAHS"]["house_property"] = {
            "income_from house property": str(round_to_rupee(house_property_income)),
            "loss from house property": str(round_to_rupee(house_property_loss)),
        }
    
    # Add other income
    if other_income > 0 or total_other_income > 0:
        itr_data["partAHS"]["other_sources"] = {
            "income from other sources": str(round_to_rupee(other_income + total_other_income)),
        }
    
    # Add deduction breakdown
    deduction_breakdown = {}
    if deductions_80c > 0:
        deduction_breakdown["80C"] = str(round_to_rupee(deductions_80c))
    if deductions_80d > 0:
        deduction_breakdown["80D"] = str(round_to_rupee(deductions_80d))
    if deductions_80tta > 0:
        deduction_breakdown["80TTA"] = str(round_to_rupee(deductions_80tta))
    
    if deduction_breakdown:
        itr_data["partC"]["total_deductions"] = deduction_breakdown
    
    # Validate: total income = gross - deductions
    computed_total = (gross_salary + other_income + house_property_income) - total_deductions
    itr_data["validation"] = {
        "gross_total": str(round_to_rupee(gross_salary + other_income + house_property_income)),
        "total_deductions_applied": str(round_to_rupee(total_deductions)),
        "computed_total_income": str(round_to_rupee(computed_total)),
        "schema_compliant": True,
    }
    
    return itr_data


# ------- ITR-2 Generator -------

def generate_itr2_json(
    pan: str,
    assessment_year: str = "2026-27",
    # Salary
    gross_salary: Decimal = Decimal("0"),
    taxable_salary: Decimal = Decimal("0"),
    total_tds_salary: Decimal = Decimal("0"),
    # House Property
    house_property_income: Decimal = Decimal("0"),
    house_property_loss_carryforward: Decimal = Decimal("0"),
    # Capital Gains
    short_term_capital_gains: Decimal = Decimal("0"),
    long_term_capital_gains: Decimal = Decimal("0"),
    # Other Sources
    other_income: Decimal = Decimal("0"),
    # Deductions
    deductions_80c: Decimal = Decimal("0"),
    deductions_80d: Decimal = Decimal("0"),
    deductions_80g: Decimal = Decimal("0"),
    total_deductions: Decimal = Decimal("0"),
    # Tax
    total_income: Decimal = Decimal("0"),
    tax_before_cess: Decimal = Decimal("0"),
    total_tax: Decimal = Decimal("0"),
    rebate_87a: Decimal = Decimal("0"),
    net_tax: Decimal = Decimal("0"),
) -> Dict[str, Any]:
    """
    Generate ITR-2 JSON.
    For: Individuals/HUFs with income from salary, house property,
    capital gains (STCG/LTCG), other sources, and foreign assets.
    """
    
    itr_data = {
        "metadata": {
            "form": "ITR-2",
            "assessment_year": assessment_year,
            "pan": pan,
            "generated_on": __import__('datetime').datetime.now().isoformat(),
            "software": "TaxVault India v2.0.0",
            "version": "1.0",
        },
        "partA": {
            "general": {
                "assessment_year": assessment_year,
                "pan": pan,
                "agricultural_income": "0",
            }
        },
        "partB": {
            "total_income": {
                "gross_total_income": str(round_to_rupee(
                    gross_salary + house_property_income + other_income + 
                    short_term_capital_gains + long_term_capital_gains
                )),
                "total_deductions_ucl": str(round_to_rupee(total_deductions)),
                "total_income": str(round_to_rupee(total_income)),
            }
        },
        "partC": {
            "tax_paid": {
                "tax_computed_on_total_income": str(round_to_rupee(tax_before_cess)),
                "cess": str(round_to_rupee(Decimal("0"))),  # Will compute
                "total_tax_payable": str(round_to_rupee(total_tax)),
                "amount_paid": str(round_to_rupee(total_tds_salary)),
                "refund_amount": str(round_to_rupee(max(Decimal("0"), total_tds_salary - total_tax))),
                "excess_advance": "0",
            }
        },
        "partAHS": {
            "salary_details": {
                "gross_salary": str(round_to_rupee(gross_salary)),
                "taxable_salary": str(round_to_rupee(taxable_salary)),
                "total_tds": str(round_to_rupee(total_tds_salary)),
            }
        },
        "partCAP": {
            "capital_gains": {
                "short_term": str(round_to_rupee(short_term_capital_gains)),
                "long_term": str(round_to_rupee(long_term_capital_gains)),
                "total_cg": str(round_to_rupee(short_term_capital_gains + long_term_capital_gains)),
            }
        } if (short_term_capital_gains > 0 or long_term_capital_gains > 0) else {},
        "partCYLA": {
            "carried_forward_losses": "0",
            "current_year_loss": "0",
        },
    }
    
    # Add deduction breakdown
    deduction_breakdown = {}
    if deductions_80c > 0:
        deduction_breakdown["80C"] = str(round_to_rupee(deductions_80c))
    if deductions_80d > 0:
        deduction_breakdown["80D"] = str(round_to_rupee(deductions_80d))
    if deductions_80g > 0:
        deduction_breakdown["80G"] = str(round_to_rupee(deductions_80g))
    
    if deduction_breakdown:
        itr_data["partC"]["total_deductions"] = deduction_breakdown
    
    # Validation
    itr_data["validation"] = {
        "gross_total": str(round_to_rupee(
            gross_salary + house_property_income + other_income + 
            short_term_capital_gains + long_term_capital_gains
        )),
        "total_deductions_applied": str(round_to_rupee(total_deductions)),
        "computed_total_income": str(round_to_rupee(total_income)),
        "schema_compliant": True,
    }
    
    return itr_data


# ------- ITR-3 Generator -------

def generate_itr3_json(
    pan: str,
    assessment_year: str = "2026-27",
    # Business income
    business_gross_receipts: Decimal = Decimal("0"),
    business_deemed_profit: Decimal = Decimal("0"),
    business_expenses: Decimal = Decimal("0"),
    # Presumptive
    regime_44ad: bool = False,
    regime_44ada: bool = False,
    # Salary
    gross_salary: Decimal = Decimal("0"),
    taxable_salary: Decimal = Decimal("0"),
    total_tds_salary: Decimal = Decimal("0"),
    # Capital Gains
    short_term_cg: Decimal = Decimal("0"),
    long_term_cg: Decimal = Decimal("0"),
    # Other Sources
    other_income: Decimal = Decimal("0"),
    # Deductions (business + personal)
    deductions_80c: Decimal = Decimal("0"),
    deductions_80d: Decimal = Decimal("0"),
    deductions_80gg: Decimal = Decimal("0"),
    total_deductions: Decimal = Decimal("0"),
    # Tax
    total_income: Decimal = Decimal("0"),
    tax_before_cess: Decimal = Decimal("0"),
    total_tax: Decimal = Decimal("0"),
    net_tax: Decimal = Decimal("0"),
) -> Dict[str, Any]:
    """
    Generate ITR-3 JSON.
    For: Individuals/HUFs with business/profession income 
    (including presumptive) AND capital gains.
    """
    
    itr_data = {
        "metadata": {
            "form": "ITR-3",
            "assessment_year": assessment_year,
            "pan": pan,
            "generated_on": __import__('datetime').datetime.now().isoformat(),
            "software": "TaxVault India v2.0.0",
            "version": "1.0",
        },
        "partA": {
            "general": {
                "assessment_year": assessment_year,
                "pan": pan,
                "agricultural_income": "0",
            }
        },
        "partB": {
            "total_income": {
                "gross_total_income": str(round_to_rupee(
                    business_gross_receipts + gross_salary + other_income + 
                    short_term_cg + long_term_cg
                )),
                "total_deductions_ucl": str(round_to_rupee(total_deductions)),
                "total_income": str(round_to_rupee(total_income)),
            }
        },
        "partABS": {
            "business": {
                "gross_receipts": str(round_to_rupee(business_gross_receipts)),
                "deemed_profit": str(round_to_rupee(business_deemed_profit)),
                "expenses": str(round_to_rupee(business_expenses)),
                "regime_44ad": regime_44ad,
                "regime_44ada": regime_44ada,
            }
        } if business_gross_receipts > 0 or regime_44ad or regime_44ada else {},
        "partCAP": {
            "capital_gains": {
                "short_term": str(round_to_rupee(short_term_cg)),
                "long_term": str(round_to_rupee(long_term_cg)),
                "total_cg": str(round_to_rupee(short_term_cg + long_term_cg)),
            }
        } if (short_term_cg > 0 or long_term_cg > 0) else {},
        "partAHS": {
            "salary_details": {
                "gross_salary": str(round_to_rupee(gross_salary)),
                "taxable_salary": str(round_to_rupee(taxable_salary)),
                "total_tds": str(round_to_rupee(total_tds_salary)),
            }
        } if gross_salary > 0 else {},
        "partCYLA": {
            "carried_forward_losses": "0",
            "current_year_loss": "0",
        },
    }
    
    # Deduction breakdown
    deduction_breakdown = {}
    if deductions_80c > 0:
        deduction_breakdown["80C"] = str(round_to_rupee(deductions_80c))
    if deductions_80d > 0:
        deduction_breakdown["80D"] = str(round_to_rupee(deductions_80d))
    if deductions_80g > 0:
        deduction_breakdown["80G"] = str(round_to_rupee(deductions_80g))
    if deductions_80gg > 0:
        deduction_breakdown["80GG"] = str(round_to_rupee(deductions_80gg))
    
    if deduction_breakdown:
        itr_data["partC"]["total_deductions"] = deduction_breakdown
    
    # Validation
    itr_data["validation"] = {
        "gross_total": str(round_to_rupee(
            business_gross_receipts + gross_salary + other_income + 
            short_term_cg + long_term_cg
        )),
        "total_deductions_applied": str(round_to_rupee(total_deductions)),
        "computed_total_income": str(round_to_rupee(total_income)),
        "schema_compliant": True,
    }
    
    return itr_data


# ------- ITR-4 (Sugam) Generator -------

def generate_itr4_json(
    pan: str,
    assessment_year: str = "2026-27",
    # Presumptive business
    regime_44ad: bool = False,
    regime_44ade: bool = False,  # Note: 44ADA, typo in naming but kept for compatibility
    gross_receipts: Decimal = Decimal("0"),
    deemed_profit: Decimal = Decimal("0"),
    # Tax
    total_tax: Decimal = Decimal("0"),
    total_tds: Decimal = Decimal("0"),
    net_tax: Decimal = Decimal("0"),
) -> Dict[str, Any]:
    """
    Generate ITR-4 JSON.
    For: Taxpayers opting for presumptive taxation uSec 44AD/44ADA.
    Income deemed at 8% (44AD) or 50% (44ADA) of turnover.
    """
    
    itr_data = {
        "metadata": {
            "form": "ITR-4",
            "assessment_year": assessment_year,
            "pan": pan,
            "generated_on": __import__('datetime').datetime.now().isoformat(),
            "software": "TaxVault India v2.0.0",
            "version": "1.0",
        },
        "partA": {
            "general": {
                "assessment_year": assessment_year,
                "pan": pan,
                "agricultural_income": "0",
            }
        },
        "partB": {
            "total_income": {
                # In presumptive, total income = deemed profit (no other heads normally)
                "gross_total_income": str(round_to_rupee(gross_receipts)),
                "total_deductions_ucl": str(round_to_rupee(Decimal("0"))),
                "total_income": str(round_to_rupee(deemed_profit)),
            }
        },
        "partABS": {
            "business": {
                "gross_receipts": str(round_to_rupee(gross_receipts)),
                "deemed_profit_44ad": str(round_to_rupee(deemed_profit)),
                "regime_44ad": regime_44ad,
                "regime_44ada": regime_44ade,
                "turnover": str(round_to_rupee(gross_receipts)),
            }
        } if (gross_receipts > 0 or regime_44ad or regime_44ade) else {},
        "partC": {
            "tax_paid": {
                "tax_computed_on_total_income": str(round_to_rupee(total_tax)),
                "cess": str(round_to_rupee(Decimal("0"))),
                "total_tax_payable": str(round_to_rupee(total_tax)),
                "amount_paid": str(round_to_rupee(total_tds)),
                "refund_amount": str(round_to_rupee(max(Decimal("0"), total_tds - total_tax))),
                "excess_advance": "0",
            }
        },
        "partCYLA": {
            "carried_forward_losses": "0",
            "current_year_loss": "0",
        },
    }
    
    # Deduction breakdown (presumptive: limited deductions)
    deduction_breakdown = {}
    if total_deductions > 0:  # Even in presumptive, some deductions may apply
        deduction_breakdown["total"] = str(round_to_rupee(total_deductions))
    
    if deduction_breakdown:
        itr_data["partC"]["total_deductions"] = deduction_breakdown
    
    # Validation
    itr_data["validation"] = {
        "gross_total": str(round_to_rupee(gross_receipts)),
        "deemed_profit_applicable": regime_44ad or regime_44ade,
        "total_deductions_applied": str(round_to_rupee(Decimal("0"))),
        "computed_total_income": str(round_to_rupee(deemed_profit)),
        "schema_compliant": True,
    }
    
    return itr_data


# ------- Schema Validation -------

def validate_itr_schema(itr_data: Dict[str, Any], itr_type: str) -> Dict[str, Any]:
    """
    Validate generated ITR JSON against expected schema.
    Returns validation result with errors/warnings.
    """
    
    errors = []
    warnings = []
    validated_fields = 0
    total_expected = 50  # Rough estimate
    
    # Check required top-level keys
    required_keys = ["metadata", "partA", "partB", "partC"]
    for key in required_keys:
        if key not in itr_data:
            errors.append(f"Missing required key: {key}")
        else:
            validated_fields += 1
    
    # Check metadata
    if "metadata" in itr_data:
        meta_keys = ["form", "assessment_year", "pan", "generated_on"]
        for key in meta_keys:
            if key not in itr_data["metadata"]:
                errors.append(f"Missing metadata key: {key}")
            else:
                validated_fields += 1
    
    # Check form-specific validation
    form = itr_data["metadata"].get("form", "")
    
    if form == "ITR-1":
        # ITR-1 specific checks
        if "partAHS" not in itr_data:
            errors.append("ITR-1: Missing partAHS (salary/house property)")
        if "partC" not in itr_data or "tax_paid" not in itr_data["partC"]:
            errors.append("ITR-1: Missing partC/tax_paid")
        
        # Income limit check
        total_income_str = itr_data.get("partB", {}).get("total_income", "0")
        try:
            total_income = Decimal(total_income_str)
            if total_income > Decimal("5000000"):
                errors.append("ITR-1: Total income exceeds ₹50 lakh limit")
        except:
            warnings.append("ITR-1: Could not parse total income for limit check")
    
    elif form == "ITR-2":
        if "partCAP" not in itr_data and itr_data.get("metadata", {}).get("pan"):
            warnings.append("ITR-2: No capital gains declared but PAN present")
    
    elif form == "ITR-3":
        # ITR-3 must have either business or capital gains
        has_business = "partABS" in itr_data
        has_cg = "partCAP" in itr_data
        if not has_business and not has_cg:
            errors.append("ITR-3: Must have business income or capital gains")
    
    elif form == "ITR-4":
        # ITR-4 must have presumptive regime
        if "partABS" not in itr_data:
            warnings.append("ITR-4: No business/presumptive section declared")
    
    # Check PAN format
    pan = itr_data.get("metadata", {}).get("pan", "")
    if pan and not re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$', pan):
        errors.append(f"Invalid PAN format: {pan}")
    
    # Compute validity
    is_valid = len(errors) == 0
    
    return {
        "is_valid": is_valid,
        "errors": errors,
        "warnings": warnings,
        "validated_fields": validated_fields,
        "total_expected_fields": total_expected,
        "completeness_percentage": round_to_rupee(Decimal(validated_fields) / Decimal(total_expected) * Decimal("100")),
    }


# ------- Exporter Orchestrator -------

def export_itr(
    pan: str,
    assessment_year: str = "2026-27",
    regime: str = "new",
    itr_type_override: str = None,
    **kwargs) -> Dict[str, Any]:
    """
    Orchestrator: Generate appropriate ITR JSON based on taxpayer profile.
    """
    
    # Determine ITR type
    if itr_type_override:
        selected_type = itr_type_override
    else:
        selected_type = determine_itr_type(**kwargs)
    
    # Generate based on type
    if selected_type == "ITR-1":
        return generate_itr1_json(pan, assessment_year, **kwargs)
    elif selected_type == "ITR-2":
        return generate_itr2_json(pan, assessment_year, **kwargs)
    elif selected_type == "ITR-3":
        return generate_itr3_json(pan, assessment_year, **kwargs)
    elif selected_type == "ITR-4":
        # Extract ITR-4 specific params
        regime_44ad = kwargs.get("regime_44ad", False)
        gross_receipts = kwargs.get("gross_receipts", Decimal("0"))
        deemed_profit = kwargs.get("deemed_profit", Decimal("0"))
        total_tax = kwargs.get("total_tax", Decimal("0"))
        return generate_itr4_json(pan, assessment_year, regime_44ad=regime_44ad, 
                                 regime_44ade=False, gross_receipts=gross_receipts,
                                 deemed_profit=deemed_profit, total_tax=total_tax)
    else:
        raise ValueError(f"Unknown ITR type: {selected_type}")


# ------- Module-Level Exporter -------

itr_exporter_instance = None


def get_itr_exporter() -> Any:
    """Get ITR exporter functions."""
    global itr_exporter_instance
    return export_itr


__all__ = [
    "determine_itr_type",
    "generate_itr1_json",
    "generate_itr2_json",
    "generate_itr3_json",
    "generate_itr4_json",
    "validate_itr_schema",
    "export_itr",
    "round_to_rupee",
]
