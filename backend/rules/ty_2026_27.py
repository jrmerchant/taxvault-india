"""
Tax Rules and CII Data for TY 2026-27
Aligned with backend/engine/tax_engine.py (Finance Act 2025 / Sec 115BAC).
"""
from decimal import Decimal
from typing import List, Dict, Any, Optional

# Tax Slabs - New Regime (Sec 115BAC)
NEW_REGIME_SLABs: List[Dict[str, Any]] = [
    {"min": Decimal("0"), "max": Decimal("400000"), "rate": Decimal("0"), "label": "No tax"},
    {"min": Decimal("400000"), "max": Decimal("800000"), "rate": Decimal("5"), "label": "5%"},
    {"min": Decimal("800000"), "max": Decimal("1200000"), "rate": Decimal("10"), "label": "10%"},
    {"min": Decimal("1200000"), "max": Decimal("1600000"), "rate": Decimal("15"), "label": "15%"},
    {"min": Decimal("1600000"), "max": Decimal("2000000"), "rate": Decimal("20"), "label": "20%"},
    {"min": Decimal("2000000"), "max": Decimal("2400000"), "rate": Decimal("25"), "label": "25%"},
    {"min": Decimal("2400000"), "max": None, "rate": Decimal("30"), "label": "30%"},
]

# Tax Slabs - Old Regime (individuals under age 60)
OLD_REGIME_SLABs: List[Dict[str, Any]] = [
    {"min": Decimal("0"), "max": Decimal("250000"), "rate": Decimal("0"), "label": "No tax"},
    {"min": Decimal("250000"), "max": Decimal("500000"), "rate": Decimal("5"), "label": "5%"},
    {"min": Decimal("500000"), "max": Decimal("1000000"), "rate": Decimal("20"), "label": "20%"},
    {"min": Decimal("1000000"), "max": None, "rate": Decimal("30"), "label": "30%"},
]

# Rebate u/s 87A
NEW_REGIME_REBATE_U87A = {
    "incomeThreshold": Decimal("1200000"),
    "fullRebate": Decimal("60000"),
    "marginalRelief": True,
}

OLD_REGIME_REBATE_U87A = {
    "incomeThreshold": Decimal("500000"),
    "fullRebate": Decimal("12500"),
    "marginalRelief": False,
}

# Surcharge
NEW_REGIME_SURCHARGE = {
    "rateThreshold": Decimal("5000000"),
    "slabs": [
        {"threshold": Decimal("5000000"), "rate": Decimal("10"), "label": "10% above ₹50L up to ₹1Cr"},
        {"threshold": Decimal("10000000"), "rate": Decimal("15"), "label": "15% above ₹1Cr up to ₹2Cr"},
        {"threshold": Decimal("20000000"), "rate": Decimal("25"), "label": "25% above ₹2Cr (capped)"},
    ],
}

OLD_REGIME_SURCHARGE = {
    "rateThreshold": Decimal("5000000"),
    "slabs": [
        {"threshold": Decimal("5000000"), "rate": Decimal("10"), "label": "10% above ₹50L up to ₹1Cr"},
        {"threshold": Decimal("10000000"), "rate": Decimal("15"), "label": "15% above ₹1Cr up to ₹2Cr"},
        {"threshold": Decimal("20000000"), "rate": Decimal("25"), "label": "25% above ₹2Cr up to ₹5Cr"},
        {"threshold": Decimal("50000000"), "rate": Decimal("37"), "label": "37% above ₹5Cr"},
    ],
}

CII_DATA = {
    "baseYear": 2023,
    "baseIndex": 348,
    "currentYear": 2024,
    "currentIndex": 1484,
}

SECTION_80C_LIMIT = Decimal("150000")
SECTION_80D_LIMIT_FAMILY = Decimal("25000")
SECTION_80D_LIMIT_PARENT = Decimal("50000")
SECTION_80G_LIMIT = None

TAX_YEAR = "2026-27"
FINANCE_ACT = "2026"
INCOME_TAX_ACT = "2025"


def get_new_regime_slabs() -> List[Dict[str, Any]]:
    return NEW_REGIME_SLABs


def get_old_regime_slabs() -> List[Dict[str, Any]]:
    return OLD_REGIME_SLABs


def get_cii(base_year: Optional[int] = None, current_year: Optional[int] = None) -> Dict[str, int]:
    return CII_DATA


def get_rebate_u87a(regime: str = "new") -> Dict[str, Any]:
    return NEW_REGIME_REBATE_U87A if regime == "new" else OLD_REGIME_REBATE_U87A


def get_surcharge(regime: str = "new") -> Dict[str, Any]:
    return NEW_REGIME_SURCHARGE if regime == "new" else OLD_REGIME_SURCHARGE


TAX_RULES_2026_27 = {
    "taxYear": TAX_YEAR,
    "financeAct": FINANCE_ACT,
    "incomeTaxAct": INCOME_TAX_ACT,
    "taxSlabs": {
        "newRegime": {
            "name": "New Regime Sec 115BAC",
            "default": True,
            "slabs": [
                {"min": "0", "max": "400000", "rate": 0, "label": "No tax"},
                {"min": "400000", "max": "800000", "rate": 5, "label": "5%"},
                {"min": "800000", "max": "1200000", "rate": 10, "label": "10%"},
                {"min": "1200000", "max": "1600000", "rate": 15, "label": "15%"},
                {"min": "1600000", "max": "2000000", "rate": 20, "label": "20%"},
                {"min": "2000000", "max": "2400000", "rate": 25, "label": "25%"},
                {"min": "2400000", "max": None, "rate": 30, "label": "30%"},
            ],
            "rebateU87A": {"incomeThreshold": 1200000, "fullRebate": 60000, "marginalRelief": True},
            "surcharge": {
                "rateThreshold": 5000000,
                "slabs": [
                    {"threshold": 5000000, "rate": 10, "label": "10% above ₹50L up to ₹1Cr"},
                    {"threshold": 10000000, "rate": 15, "label": "15% above ₹1Cr up to ₹2Cr"},
                    {"threshold": 20000000, "rate": 25, "label": "25% above ₹2Cr (capped)"},
                ],
            },
            "cess": 4,
        },
        "oldRegime": {
            "name": "Old Regime (under 60, with deductions)",
            "default": False,
            "slabs": [
                {"min": "0", "max": "250000", "rate": 0, "label": "No tax"},
                {"min": "250000", "max": "500000", "rate": 5, "label": "5%"},
                {"min": "500000", "max": "1000000", "rate": 20, "label": "20%"},
                {"min": "1000000", "max": None, "rate": 30, "label": "30%"},
            ],
            "rebateU87A": {"incomeThreshold": 500000, "fullRebate": 12500, "marginalRelief": False},
            "surcharge": {
                "rateThreshold": 5000000,
                "slabs": [
                    {"threshold": 5000000, "rate": 10, "label": "10% above ₹50L up to ₹1Cr"},
                    {"threshold": 10000000, "rate": 15, "label": "15% above ₹1Cr up to ₹2Cr"},
                    {"threshold": 20000000, "rate": 25, "label": "25% above ₹2Cr up to ₹5Cr"},
                    {"threshold": 50000000, "rate": 37, "label": "37% above ₹5Cr"},
                ],
            },
            "cess": 4,
        },
    },
    "sections": {
        "80C": {"limit": 150000},
        "80D": {"limit_family": 25000, "limit_parent": 50000},
    },
}
