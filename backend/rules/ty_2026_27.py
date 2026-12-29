"""
Tax Rules and CII Data for TY 2026-27
Embedded directly for reliability - no external JSON dependencies.
"""
from decimal import Decimal
from typing import List, Dict, Any, Optional

# Tax Slabs - New Regime (Sec 115ACA)
NEW_REGIME_SLABs: List[Dict[str, Any]] = [
    {"min": Decimal("0"), "max": Decimal("400000"), "rate": Decimal("0"), "label": "No tax"},
    {"min": Decimal("400001"), "max": Decimal("800000"), "rate": Decimal("5"), "label": "5%"},
    {"min": Decimal("800001"), "max": Decimal("1200000"), "rate": Decimal("10"), "label": "10%"},
    {"min": Decimal("1200001"), "max": Decimal("1600000"), "rate": Decimal("15"), "label": "15%"},
    {"min": Decimal("1600001"), "max": Decimal("2000000"), "rate": Decimal("20"), "label": "20%"},
    {"min": Decimal("2000001"), "max": None, "rate": Decimal("30"), "label": "30%"},
]

# Tax Slabs - Old Regime
OLD_REGIME_SLABs: List[Dict[str, Any]] = [
    {"min": Decimal("0"), "max": Decimal("300000"), "rate": Decimal("0"), "label": "No tax"},
    {"min": Decimal("300001"), "max": Decimal("600000"), "rate": Decimal("5"), "label": "5%"},
    {"min": Decimal("600001"), "max": Decimal("900000"), "rate": Decimal("10"), "label": "10%"},
    {"min": Decimal("900001"), "max": Decimal("1200000"), "rate": Decimal("15"), "label": "15%"},
    {"min": Decimal("1200001"), "max": Decimal("1500000"), "rate": Decimal("20"), "label": "20%"},
    {"min": Decimal("1500001"), "max": None, "rate": Decimal("30"), "label": "30%"},
]

# Rebate u87A - New Regime
NEW_REGIME_REBATE_U87A = {
    "incomeThreshold": Decimal("700000"),
    "fullRebate": Decimal("25000"),
    "partialRebateThreshold": Decimal("700001"),
    "partialRebateFormula": "rebate = 25000 - (totalIncome - 700000) * 0.25",
}

# Rebate u87A - Old Regime
OLD_REGIME_REBATE_U87A = {
    "incomeThreshold": Decimal("500000"),
    "fullRebate": Decimal("25000"),
    "partialRebateThreshold": Decimal("500001"),
    "partialRebateFormula": "rebate = 25000 - (totalIncome - 500000) * 0.25",
}

# Surcharge - New Regime
NEW_REGIME_SURCHARGE = {
    "rateThreshold": Decimal("5000000"),
    "slabs": [
        {"threshold": Decimal("5000000"), "rate": Decimal("10"), "label": "10% up to ₹50 lakh"},
        {"threshold": Decimal("10000000"), "rate": Decimal("15"), "label": "15% up to ₹1 crore"},
        {"threshold": Decimal("20000000"), "rate": Decimal("25"), "label": "25% up to ₹2 crore"},
        {"threshold": None, "rate": Decimal("37"), "label": "37% above ₹2 crore"},
    ],
}

# Surcharge - Old Regime
OLD_REGIME_SURCHARGE = {
    "rateThreshold": Decimal("5000000"),
    "slabs": [
        {"threshold": Decimal("5000000"), "rate": Decimal("10"), "label": "10% up to ₹50 lakh"},
        {"threshold": Decimal("10000000"), "rate": Decimal("15"), "label": "15% up to ₹1 crore"},
        {"threshold": Decimal("20000000"), "rate": Decimal("25"), "label": "25% up to ₹2 crore"},
        {"threshold": None, "rate": Decimal("37"), "label": "37% above ₹2 crore"},
    ],
}

# CII Data - must be at module level for main.py import
CII_DATA = {
    "baseYear": 2023,
    "baseIndex": 348,
    "currentYear": 2024,
    "currentIndex": 1484,
}

# Section Limits - must be at module level for main.py import
SECTION_80C_LIMIT = Decimal("150000")
SECTION_80D_LIMIT_FAMILY = Decimal("25000")
SECTION_80D_LIMIT_PARENT = Decimal("50000")
SECTION_80G_LIMIT = None  # Varies by donation

# Tax Year
TAX_YEAR = "2026-27"
FINANCE_ACT = "2026"
INCOME_TAX_ACT = "2025"


def get_new_regime_slabs() -> List[Dict[str, Any]]:
    """Get new regime tax slabs."""
    return NEW_REGIME_SLABs


def get_old_regime_slabs() -> List[Dict[str, Any]]:
    """Get old regime tax slabs."""
    return OLD_REGIME_SLABs


def get_cii(base_year: Optional[int] = None, current_year: Optional[int] = None) -> Dict[str, int]:
    """Get CII values for indexation."""
    if base_year and current_year:
        # For custom years, return what we have
        return CII_DATA
    return CII_DATA


def get_rebate_u87a(regime: str = "new") -> Dict[str, Any]:
    """Get rebate u87A parameters for the specified regime."""
    if regime == "new":
        return NEW_REGIME_REBATE_U87A
    return OLD_REGIME_REBATE_U87A


def get_surcharge(regime: str = "new") -> Dict[str, Any]:
    """Get surcharge parameters for the specified regime."""
    if regime == "new":
        return NEW_REGIME_SURCHARGE
    return OLD_REGIME_SURCHARGE


# Module-level exports that main.py expects
TAX_RULES_2026_27 = {
    "taxYear": "2026-27",
    "financeAct": "2026",
    "incomeTaxAct": "2025",
    "taxSlabs": {
        "newRegime": {
            "name": "New Regime Sec 115ACA",
            "default": True,
            "slabs": [
                {"min": "0", "max": "400000", "rate": 0, "label": "No tax"},
                {"min": "400001", "max": "800000", "rate": 5, "label": "5%"},
                {"min": "800001", "max": "1200000", "rate": 10, "label": "10%"},
                {"min": "1200001", "max": "1600000", "rate": 15, "label": "15%"},
                {"min": "1600001", "max": "2000000", "rate": 20, "label": "20%"},
                {"min": "2000001", "max": None, "rate": 30, "label": "30%"},
            ],
            "rebateU87A": {
                "incomeThreshold": 700000,
                "fullRebate": 25000,
                "partialRebateThreshold": 700001,
                "partialRebateFormula": "rebate = 25000 - (totalIncome - 700000) * 0.25"
            },
            "surcharge": {
                "rateThreshold": 5000000,
                "slabs": [
                    {"threshold": 5000000, "rate": 10, "label": "10% up to ₹50 lakh"},
                    {"threshold": 10000000, "rate": 15, "label": "15% up to ₹1 crore"},
                    {"threshold": 20000000, "rate": 25, "label": "25% up to ₹2 crore"},
                    {"threshold": None, "rate": 37, "label": "37% above ₹2 crore"}
                ]
            },
            "cess": 4
        },
        "oldRegime": {
            "name": "Old Regime (with deductions)",
            "default": False,
            "slabs": [
                {"min": "0", "max": "300000", "rate": 0, "label": "No tax"},
                {"min": "300001", "max": "600000", "rate": 5, "label": "5%"},
                {"min": "600001", "max": "900000", "rate": 10, "label": "10%"},
                {"min": "900001", "max": "1200000", "rate": 15, "label": "15%"},
                {"min": "1200001", "max": "1500000", "rate": 20, "label": "20%"},
                {"min": "1500001", "max": None, "rate": 30, "label": "30%"}
            ],
            "rebateU87A": {
                "incomeThreshold": 500000,
                "fullRebate": 25000,
                "partialRebateThreshold": 500001,
                "partialRebateFormula": "rebate = 25000 - (totalIncome - 500000) * 0.25"
            },
            "surcharge": {
                "rateThreshold": 5000000,
                "slabs": [
                    {"threshold": 5000000, "rate": 10, "label": "10% up to ₹50 lakh"},
                    {"threshold": 10000000, "rate": 15, "label": "15% up to ₹1 crore"},
                    {"threshold": 20000000, "rate": 25, "label": "25% up to ₹2 crore"},
                    {"threshold": None, "rate": 37, "label": "37% above ₹2 crore"}
                ]
            },
            "cess": 4
        }
    },
    "sections": {
        "80C": {"limit": 150000},
        "80D": {"limit_family": 25000, "limit_parent": 50000}
    }
}
