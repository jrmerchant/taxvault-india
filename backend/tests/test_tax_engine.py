"""Unit tests for TaxEngineTY202627 and /api/tax/compare-regimes math."""
import asyncio
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine.tax_engine import get_tax_engine
import main
from database import get_db


def test_new_regime_slabs_and_rebate():
    eng = get_tax_engine("new")

    # Non-salaried ₹12L -> ₹60k tax, full u/s 87A rebate -> ₹0; ignores 80C/80D
    r = eng.compute_tax(Decimal("1200000"), Decimal("150000"), is_salaried=False)
    assert r.total_deductions == Decimal("0")
    assert r.total_income == Decimal("1200000")
    assert r.rebate_u87a == Decimal("60000.00")
    assert r.total_tax_payable == Decimal("0.00")

    # Salaried ₹12.75L -> ₹75k std deduction -> ₹12L taxable -> ₹0 tax!
    r = eng.compute_tax(Decimal("1275000"), Decimal("0"), is_salaried=True)
    assert r.total_deductions == Decimal("75000")
    assert r.total_income == Decimal("1200000")
    assert r.rebate_u87a == Decimal("60000.00")
    assert r.total_tax_payable == Decimal("0.00")

    # Standard deduction capped at gross income
    r = eng.compute_tax(Decimal("40000"), Decimal("0"), is_salaried=True)
    assert r.total_deductions == Decimal("40000")
    assert r.total_income == Decimal("0")
    assert r.total_tax_payable == Decimal("0.00")

    # ₹12.10L non-salaried -> marginal relief caps tax before cess at ₹10,000 -> ₹10,400
    r = eng.compute_tax(Decimal("1210000"))
    assert r.net_tax_after_rebate == Decimal("10000.00")
    assert r.cess_4_percent == Decimal("400.00")
    assert r.total_tax_payable == Decimal("10400.00")

    # New Regime slabs are uniform across ages (age 30 vs 65 vs 85 identical)
    r30 = eng.compute_tax(Decimal("2000000"), age=30)
    r65 = eng.compute_tax(Decimal("2000000"), age=65)
    r85 = eng.compute_tax(Decimal("2000000"), age=85)
    assert r30.total_tax_payable == r65.total_tax_payable == r85.total_tax_payable == Decimal("208000.00")

    # ₹25L -> ₹3,30,000 + 4% = ₹3,43,200
    r = eng.compute_tax(Decimal("2500000"))
    assert r.net_tax_after_rebate == Decimal("330000.00")
    assert r.total_tax_payable == Decimal("343200.00")

    # ₹3Cr -> surcharge capped at 25% in new regime
    r = eng.compute_tax(Decimal("30000000"))
    expected_surcharge = r.net_tax_after_rebate * Decimal("0.25")
    assert r.tax_before_cess == (r.net_tax_after_rebate + expected_surcharge).quantize(Decimal("0.01"))


def test_old_regime_slabs_deductions_and_age():
    eng = get_tax_engine("old")

    # Under 60: ₹5L, no deductions -> ₹12,500 tax, full rebate -> ₹0
    r = eng.compute_tax(Decimal("500000"), Decimal("0"), is_salaried=False, age=30)
    assert r.rebate_u87a == Decimal("12500.00")
    assert r.total_tax_payable == Decimal("0.00")

    # Under 60, non-salaried: ₹12L gross, ₹1.5L 80C -> taxable ₹10.5L -> ₹1,27,500 + 4% = ₹1,32,600
    r = eng.compute_tax(Decimal("1200000"), Decimal("150000"), is_salaried=False, age=30)
    assert r.total_deductions == Decimal("150000")
    assert r.total_income == Decimal("1050000")
    assert r.net_tax_after_rebate == Decimal("127500.00")
    assert r.total_tax_payable == Decimal("132600.00")

    # Under 60, salaried: ₹12L gross, ₹1.5L 80C, ₹50k std ded -> taxable ₹10L
    # 0-2.5L: 0, 2.5-5L: 12,500, 5-10L: 1,00,000 = ₹1,12,500 + 4% = ₹1,17,000
    r = eng.compute_tax(Decimal("1200000"), Decimal("150000"), is_salaried=True, age=30)
    assert r.total_deductions == Decimal("200000")
    assert r.total_income == Decimal("1000000")
    assert r.net_tax_after_rebate == Decimal("112500.00")
    assert r.total_tax_payable == Decimal("117000.00")

    # Senior Citizen (60-79): ₹10L taxable -> 0-3L: 0, 3-5L: 10,000, 5-10L: 1,00,000 = ₹1,10,000 + 4% = ₹1,14,400
    r = eng.compute_tax(Decimal("1000000"), Decimal("0"), is_salaried=False, age=65)
    assert r.net_tax_after_rebate == Decimal("110000.00")
    assert r.total_tax_payable == Decimal("114400.00")

    # Super Senior Citizen (80+): ₹10L taxable -> 0-5L: 0, 5-10L: 1,00,000 = ₹1,00,000 + 4% = ₹1,04,000
    r = eng.compute_tax(Decimal("1000000"), Decimal("0"), is_salaried=False, age=82)
    assert r.net_tax_after_rebate == Decimal("100000.00")
    assert r.total_tax_payable == Decimal("104000.00")

    # ₹6Cr -> 37% surcharge in old regime
    r = eng.compute_tax(Decimal("60000000"), Decimal("0"), is_salaried=False, age=30)
    expected_surcharge = r.net_tax_after_rebate * Decimal("0.37")
    assert r.tax_before_cess == (r.net_tax_after_rebate + expected_surcharge).quantize(Decimal("0.01"))


def test_compare_regimes_api():
    db = get_db()
    api_res = asyncio.run(
        main.compare_regimes(
            main.RegimeComparisonRequest(
                gross_total_income=Decimal("1200000"),
                total_deductions=Decimal("150000"),
                is_salaried=True,
                age=65,
            ),
            db,
        )
    )
    c = api_res["comparison"]
    assert c["new_standard_deduction"] == "75000"
    assert c["old_standard_deduction"] == "50000"
    assert c["new_taxable_income"] == "1125000"
    assert c["old_taxable_income"] == "1000000"
    assert c["new_regime_tax"] == "0.00"
    assert c["old_regime_tax"] == "114400.00"
    assert c["tax_difference"] == "114400.00"
    assert c["recommended_regime"] == "new"


if __name__ == "__main__":
    test_new_regime_slabs_and_rebate()
    test_old_regime_slabs_and_single_deduction() if hasattr(sys.modules[__name__], "test_old_regime_slabs_and_single_deduction") else test_old_regime_slabs_deductions_and_age()
    test_compare_regimes_api()
    print("ALL TAX ENGINE TESTS PASSED")
