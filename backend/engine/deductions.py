"""
Statutory Old Regime Deduction & Exemption Calculator (Indian Income Tax Act)
Enforces:
- Section 80C: ₹1,50,000 combined cap (investments + tuition fees for max 2 children)
- Section 80CCD(1B): ₹50,000 additional self NPS contribution (Old Regime only)
- Section 80CCD(2): Employer NPS (14% of basic in New Regime; 10% private / 14% govt in Old Regime)
- Section 80D: ₹25,000 / ₹50,000 (self/family) + ₹25,000 / ₹50,000 (parents)
- Section 24(b): Home loan interest on self-occupied property (₹2,00,000 cap, Old Regime)
- Section 80TTA / 80TTB: Savings interest ₹10,000 (<60) / Deposit interest ₹50,000 (60+)
- Section 10(13A): HRA exemption (least of 3, Old Regime only)
- Section 10(14): Children Education (₹100/mo/child, max 2) & Hostel (₹300/mo/child, max 2)
"""
from decimal import Decimal
from typing import Any, Dict, List


SEC_80C_CAP = Decimal("150000")
SEC_80CCD_1B_CAP = Decimal("50000")
SEC_24B_CAP = Decimal("200000")
SEC_80TTA_CAP = Decimal("10000")
SEC_80TTB_CAP = Decimal("50000")
MAX_CHILDREN = 2
EDU_ALLOWANCE_PER_CHILD_YEAR = Decimal("1200")
HOSTEL_ALLOWANCE_PER_CHILD_YEAR = Decimal("3600")


def _d(val: Any) -> Decimal:
    return max(Decimal(str(val or "0")), Decimal("0"))


def compute_hra_exemption(
    basic_salary: Decimal,
    hra_received: Decimal,
    rent_paid: Decimal,
    is_metro: bool = True,
) -> Decimal:
    """Section 10(13A) HRA exemption: least of actual HRA, rent - 10% basic, 50%/40% basic."""
    basic = _d(basic_salary)
    hra = _d(hra_received)
    rent = _d(rent_paid)
    if hra == 0 or rent == 0 or basic == 0:
        return Decimal("0")
    rent_minus_10 = max(rent - basic * Decimal("0.10"), Decimal("0"))
    pct = Decimal("0.50") if is_metro else Decimal("0.40")
    return min(hra, rent_minus_10, basic * pct)


def calculate_deductions(
    section_80c_investments: Decimal = Decimal("0"),
    child_tuition_fees: List[Decimal] | None = None,
    section_80d_self: Decimal = Decimal("0"),
    section_80d_parents: Decimal = Decimal("0"),
    self_senior: bool = False,
    parents_senior: bool = False,
    children_education_allowance_received: Decimal = Decimal("0"),
    hostel_allowance_received: Decimal = Decimal("0"),
    num_children: int = 0,
    nps_80ccd_1b: Decimal = Decimal("0"),
    employer_nps_80ccd_2: Decimal = Decimal("0"),
    basic_salary: Decimal = Decimal("0"),
    is_govt_employee: bool = False,
    home_loan_interest_24b: Decimal = Decimal("0"),
    savings_interest: Decimal = Decimal("0"),
    hra_received: Decimal = Decimal("0"),
    rent_paid: Decimal = Decimal("0"),
    is_metro: bool = True,
    other_deductions: Decimal = Decimal("0"),
) -> Dict[str, Any]:
    """Calculate eligible Old Regime deductions/exemptions with statutory caps and warnings."""
    warnings: List[str] = []

    inv_80c = _d(section_80c_investments)
    tuition_list = [_d(x) for x in (child_tuition_fees or []) if _d(x) > 0]

    if len(tuition_list) > MAX_CHILDREN:
        warnings.append(
            f"Section 80C tuition fees allow max {MAX_CHILDREN} children; only the top {MAX_CHILDREN} amounts were counted."
        )
        eligible_tuition_raw = sum(sorted(tuition_list, reverse=True)[:MAX_CHILDREN], Decimal("0"))
    else:
        eligible_tuition_raw = sum(tuition_list, Decimal("0"))

    raw_80c_total = inv_80c + eligible_tuition_raw
    eligible_80c = min(raw_80c_total, SEC_80C_CAP)
    if raw_80c_total > SEC_80C_CAP:
        warnings.append(
            f"Section 80C capped at ₹{SEC_80C_CAP} (₹{raw_80c_total - SEC_80C_CAP} exceeds combined limit across investments + child tuition fees)."
        )

    # Section 80CCD(1B) & 80CCD(2)
    eligible_80ccd_1b = min(_d(nps_80ccd_1b), SEC_80CCD_1B_CAP)
    basic = _d(basic_salary)
    old_80ccd2_pct = Decimal("0.14") if is_govt_employee else Decimal("0.10")
    old_80ccd2_cap = basic * old_80ccd2_pct if basic > 0 else _d(employer_nps_80ccd_2)
    new_80ccd2_cap = basic * Decimal("0.14") if basic > 0 else _d(employer_nps_80ccd_2)
    eligible_80ccd_2_old = min(_d(employer_nps_80ccd_2), old_80ccd2_cap)
    eligible_80ccd_2_new = min(_d(employer_nps_80ccd_2), new_80ccd2_cap)

    # Section 80D caps
    cap_80d_self = Decimal("50000") if self_senior else Decimal("25000")
    cap_80d_parents = Decimal("50000") if parents_senior else Decimal("25000")
    eligible_80d_self = min(_d(section_80d_self), cap_80d_self)
    eligible_80d_parents = min(_d(section_80d_parents), cap_80d_parents)
    eligible_80d = eligible_80d_self + eligible_80d_parents

    # Section 24(b) self-occupied home loan interest
    eligible_24b = min(_d(home_loan_interest_24b), SEC_24B_CAP)

    # Section 80TTA (<60) vs 80TTB (60+)
    interest_cap = SEC_80TTB_CAP if self_senior else SEC_80TTA_CAP
    interest_section = "80TTB" if self_senior else "80TTA"
    eligible_interest = min(_d(savings_interest), interest_cap)

    # Section 10(13A) HRA exemption
    eligible_hra = compute_hra_exemption(basic, hra_received, rent_paid, is_metro=is_metro)

    # Section 10(14) children allowances (Old Regime only)
    effective_children = min(max(int(num_children or len(tuition_list)), 0), MAX_CHILDREN)
    edu_cap = EDU_ALLOWANCE_PER_CHILD_YEAR * effective_children
    hostel_cap = HOSTEL_ALLOWANCE_PER_CHILD_YEAR * effective_children
    eligible_edu_allowance = min(_d(children_education_allowance_received), edu_cap)
    eligible_hostel_allowance = min(_d(hostel_allowance_received), hostel_cap)
    eligible_sec_10_14 = eligible_edu_allowance + eligible_hostel_allowance

    eligible_other = _d(other_deductions)
    total_eligible = (
        eligible_80c
        + eligible_80ccd_1b
        + eligible_80ccd_2_old
        + eligible_80d
        + eligible_24b
        + eligible_interest
        + eligible_hra
        + eligible_sec_10_14
        + eligible_other
    )

    return {
        "section_80c": {
            "investments": str(inv_80c),
            "tuition_fees_counted": str(eligible_tuition_raw),
            "raw_total": str(raw_80c_total),
            "cap": str(SEC_80C_CAP),
            "eligible": str(eligible_80c),
        },
        "section_80ccd_1b": {"cap": str(SEC_80CCD_1B_CAP), "eligible": str(eligible_80ccd_1b)},
        "section_80ccd_2": {
            "old_regime_eligible": str(eligible_80ccd_2_old),
            "new_regime_eligible": str(eligible_80ccd_2_new),
        },
        "section_80d": {
            "self_eligible": str(eligible_80d_self),
            "self_cap": str(cap_80d_self),
            "parents_eligible": str(eligible_80d_parents),
            "parents_cap": str(cap_80d_parents),
            "eligible": str(eligible_80d),
        },
        "section_24b": {"cap": str(SEC_24B_CAP), "eligible": str(eligible_24b)},
        "section_interest": {
            "section": interest_section,
            "cap": str(interest_cap),
            "eligible": str(eligible_interest),
        },
        "hra_exemption_10_13a": {"eligible": str(eligible_hra)},
        "section_10_14": {
            "children_counted": effective_children,
            "education_allowance_eligible": str(eligible_edu_allowance),
            "education_allowance_cap": str(edu_cap),
            "hostel_allowance_eligible": str(eligible_hostel_allowance),
            "hostel_allowance_cap": str(hostel_cap),
            "eligible": str(eligible_sec_10_14),
        },
        "other_deductions": str(eligible_other),
        "total_eligible_deductions": str(total_eligible),
        "regime_note": "Most deductions apply to Old Regime only. Only Sec 80CCD(2) employer NPS is allowed in New Regime Sec 115BAC.",
        "warnings": warnings,
    }
