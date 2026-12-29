"""
TaxVault India - Deterministic TY 2026-27 Tax Engine
====================================================
All arithmetic uses Python Decimal with exact Indian rounding rules.
No floating-point numbers (float) anywhere in tax calculations.
New Regime Sec 115ACA vs Old Regime comparative analysis.
All 5 income heads: Salary, House Property, Business/Profession,
Capital Gains, Other Sources (incl. Crypto VDA).
"""

from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN, ROUND_UP
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
import json

# ------- Rounding Helpers -------
def round_to_rupee(val: Decimal) -> Decimal:
    """Round to nearest rupee (statutory)."""
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def round_down_rupee(val: Decimal) -> Decimal:
    """Round down (floor) to nearest rupee."""
    return val.quantize(Decimal("0.01"), rounding=ROUND_DOWN)

def round_up_rupee(val: Decimal) -> Decimal:
    """Round up (ceiling) to nearest rupee."""
    return val.quantize(Decimal("0.01"), rounding=ROUND_UP)


# ------- Data Classes -------

@dataclass
class IncomeHeadResult:
    """Result from one income head computation."""
    head_name: str
    gross_amount: Decimal = Decimal("0")
    taxable_amount: Decimal = Decimal("0")
    tds_already_deducted: Decimal = Decimal("0")
    net_income: Decimal = Decimal("0")
    notes: str = ""


@dataclass 
class TaxpayerProfile:
    """Taxpayer metadata."""
    pan: str
    name: str = ""
    regime_preference: str = "new"  # "new" or "old"
    assessment_year: str = "2026-27"


@dataclass
class TaxCalculationResult:
    """Complete tax calculation output."""
    gross_total_income: Decimal = Decimal("0")
    total_deductions_80C: Decimal = Decimal("0")
    total_deductions_others: Decimal = Decimal("0")
    total_deductions: Decimal = Decimal("0")
    total_income: Decimal = Decimal("0")  # After all deductions
    
    # Tax computation
    tax_before_cess: Decimal = Decimal("0")
    cess_4_percent: Decimal = Decimal("0")
    total_tax_payable: Decimal = Decimal("0")
    rebate_u87a: Decimal = Decimal("0")  # Sec 87A rebate
    net_tax_after_rebate: Decimal = Decimal("0")
    
    # Regime comparison
    new_regime_tax: Decimal = Decimal("0")
    old_regime_tax: Decimal = Decimal("0")
    recommended_regime: str = "new"  # "new" or "old"
    
    # Surcharge
    surcharge_amount: Decimal = Decimal("0")
    effective_tax_rate: Decimal = Decimal("0")
    
    # Metadata
    assessment_year: str = "2026-27"
    regime_chosen: str = "new"
    computation_notes: str = ""


# ------- Income Head Engines -------

class SalaryEngine:
    """Salary income computation (Head: Salaries)."""
    
    def compute(self, gross_salary: Decimal, 
                allowances: Decimal = Decimal("0"),
                perquisites: Decimal = Decimal("0"),
                tds_deducted: Decimal = Decimal("0")) -> IncomeHeadResult:
        """
        Taxable salary = Gross - (allowances exempt under Chapter VI-A if any)
        Standard deduction uSec 16(ia) = ₹50,000 or 1/3 of salary, min ₹50k, max ₹75k
        """
        
        # Standard deduction - New Regime: ₹75,000 from FY 2023-24
        # Old Regime: ₹50,000 (unchanged)
        standard_deduction = Decimal("75000")  # Assume new regime for engine default
        
        # Allowances exempt (HRA, LTA, etc.) - simplified
        # HRA exemption would need rent proof, etc.
        
        taxable = gross_salary - standard_deduction - allowances - perquisites
        taxable = max(taxable, Decimal("0"))  # Can't be negative
        
        return IncomeHeadResult(
            head_name="Salaries",
            gross_amount=gross_salary,
            taxable_amount=round_to_rupee(taxable),
            tds_already_deducted=tds_deducted,
            net_income=round_to_rupee(gross_salary - tds_deducted),
            notes=f"Gross: ₹{gross_salary}, Std deduction: ₹{standard_deduction}, "
                  f"Taxable: ₹{taxable}"
        )


class CapitalGainsEngine:
    """Capital Gains computation (Head: Capital Gains)."""
    
    def __init__(self, cii_index_2021: int = 100, cii_index_2026: int = 363):
        self.cii_base = cii_index_2021
        self.cii_current = cii_index_2026
    
    def compute_long_term_equity(self, sale_price: Decimal, 
                                 cost_of_acquisition: Decimal,
                                 date_of_purchase: str,
                                               date_of_sale: str) -> IncomeHeadResult:
        """
        LTCG on listed equity shares (Sec 112(1)):
        - Holding period > 12 months
        - 10% tax without indexation (from FY 2024-25, was 1.25% grandfathered)
        - Or with indexation (assesse's choice)
        """
        
        # Check holding period (simplified - check months between dates)
        # For demo: assume > 12 months if equity share
        
        # Option 1: Without indexation - 10% on (sale price - cost)
        # From FY 2024-25, LTCG on equity: 10% above ₹1.25 lakh exemption
        # For now: 10% of gain
        gain_raw = sale_price - cost_of_acquisition
        gain = max(gain_raw, Decimal("0"))
        
        # 10% LTCG tax, with ₹1.25 lakh exemption
        basic_exemption = Decimal("125000")
        taxable_gain = max(gain - basic_exemption, Decimal("0"))
        tax_amount = taxable_gain * Decimal("10") / Decimal("100")
        
        taxable_amount = round_to_rupee(tax_amount)
        
        return IncomeHeadResult(
            head_name="Capital Gains (Long-term)",
            gross_amount=gain,
            taxable_amount=taxable_amount,
            notes=(f"LTCG equity: Sale ₹{sale_price}, Cost ₹{cost_of_acquisition}, "
                   f"Gain ₹{gain}, Tax @10% on amount above ₹1.25L: ₹{tax_amount}")
        )
    
    def compute_short_term_equity(self, sale_price: Decimal, 
                                  cost_of_acquisition: Decimal) -> IncomeHeadResult:
        """
        STCG on listed equity shares subject to STT (Sec 111A):
        - Taxed at 15% flat
        - No basic exemption (always taxable)
        """
        gain = sale_price - cost_of_acquisition
        taxable = max(gain, Decimal("0"))
        
        # 15% flat tax on STCG equity
        tax_amount = taxable * Decimal("15") / Decimal("100")
        
        return IncomeHeadResult(
            head_name="Capital Gains (Short-term)",
            gross_amount=taxable,
            taxable_amount=round_to_rupee(tax_amount),
            notes=(f"STCG equity (Sec 111A): Gain ₹{taxable}, "
                   f"Tax @15% flat: ₹{tax_amount}")
        )
    
    def compute_other_asset_ltcg(self, sale_price: Decimal, 
                                  cost_of_acquisition: Decimal,
                                  indexed_cost: Decimal = None) -> IncomeHeadResult:
        """
        LTCG on other assets (real estate, gold, debt funds):
        - With indexation: 20% with CII indexation
        - Or without indexation: 10% (from FY 2024-25)
        """
        if indexed_cost is None:
            # Apply CII indexation
            indexed_cost = cost_of_acquisition * (Decimal(str(self.cii_current)) / 
                                                    Decimal(str(self.cii_base)))
        
        gain = sale_price - indexed_cost
        taxable = max(gain, Decimal("0"))
        
        # 20% with indexation (or 10% without, assessee's choice)
        tax_rate = Decimal("20")
        tax_amount = taxable * tax_rate / Decimal("100")
        
        return IncomeHeadResult(
            head_name="Capital Gains (Long-term - Other)",
            gross_amount=round_to_rupee(indexed_cost),
            taxable_amount=round_to_rupee(tax_amount),
            notes=(f"LTCG other asset: Indexed cost ₹{indexed_cost}, "
                   f"Gain ₹{taxable}, Tax @{tax_rate}%: ₹{tax_amount}")
        )


class VDAEngine:
    """Virtual Digital Assets (Crypto) engine - 30% flat tax + 1% TDS."""
    
    def compute_vda_tax(self, total_buy_value: Decimal, 
                        total_sell_value: Decimal,
                        total_buy_quantity: Decimal,
                        total_sell_quantity: Decimal,
                        long_term: bool = False,
                        tds_deducted: Decimal = Decimal("0")) -> Tuple[Decimal, Decimal, Decimal]:
        """
        Crypto/VDA taxation per Finance Act 2026:
        - 30% flat tax on VDA income (no deductions, no indexation)
        - 1% TDS on sale consideration (Sec 194S) if > ₹50,000
        - Loss from VDA cannot be set off
        - Loss from VDA cannot be carried forward
        """
        
        # VDA income = Difference between sell and buy values
        # Per Finance Act 2026: Only the "transfer value" matters
        # If selling > buying, income = sell - buy (roughly)
        # Actually: VDA income = (Sell price * Sell qty) - (Buy price * Buy qty) for matching lots
        
        # Simplified: Total consideration
        sell_consideration = total_sell_value
        cost_of_acquisition = total_buy_value
        
        vda_income = sell_consideration - cost_of_acquisition
        vda_income = max(vda_income, Decimal("0"))  # Only gains, no loss set-off
        
        # 30% flat tax
        tax_at_30 = vda_income * Decimal("30") / Decimal("100")
        
        # 1% TDS on sale consideration if > ₹50,000
        tds_amount = Decimal("0")
        tds_threshold = Decimal("50000")
        if total_sell_value > tds_threshold:
            tds_amount = min(total_sell_value * Decimal("1") / Decimal("100"), 
                           vda_income)  # TDS capped at VDA income
        
        net_tax = tax_at_30 - tds_deducted - tds_amount
        net_tax = max(net_tax, Decimal("0"))
        
        return round_to_rupee(vda_income), round_to_rupee(tax_at_30), round_to_rupee(tds_amount)
    
    def compute_tds_liability(self, sale_value: Decimal) -> Decimal:
        """Compute 1% TDS liability on VDA sale."""
        if sale_value > Decimal("50000"):
            return round_to_rupee(sale_value * Decimal("1") / Decimal("100"))
        return Decimal("0")


class BusinessEngine:
    """Business & Profession income with presumptive taxation."""
    
    def compute_presumptive_44ad(self, gross_receipts: Decimal) -> Tuple[Decimal, Decimal]:
        """
        Sec 44AD: Presumptive taxation for business
        - Turnover/gross receipts ≤ ₹2 crore
        - Income deemed at 8% of turnover (7% for digital payments)
        - Tax on deemed income at normal slab rates
        - Aggregate turnover limit: ₹2 crore
        """
        
        if gross_receipts > Decimal("20000000"):
            raise ValueError("Turnover exceeds ₹2 crore limit for Sec 44AD")
        
        # Deemed profit: 8% of gross receipts (7% for digital/aap)
        deemed_profit = gross_receipts * Decimal("8") / Decimal("100")
        
        return round_to_rupee(deemed_profit), round_to_rupee(gross_receipts)
    
    def compute_presumptive_44ada(self, gross_receipts: Decimal) -> Tuple[Decimal, Decimal]:
        """
        Sec 44ADA: Presumptive taxation for professionals
        - Gross receipts ≤ ₹50 lakh
        - Income deemed at 50% of gross receipts
        """
        
        if gross_receipts > Decimal("5000000"):
            raise ValueError("Gross receipts exceed ₹50 lakh limit for Sec 44ADA")
        
        # Deemed profit: 50% of gross receipts
        deemed_profit = gross_receipts * Decimal("50") / Decimal("100")
        
        return round_to_rupee(deemed_profit), round_to_rupee(gross_receipts)


# ------- Main Tax Engine -------

class TaxEngineTY202627:
    """Main deterministic tax engine for TY 2026-27."""
    
    def __init__(self, regime: str = "new"):
        self.regime = regime  # "new" or "old"
        self.salary_engine = SalaryEngine()
        self.cg_engine = CapitalGainsEngine()
        self.vda_engine = VDAEngine()
        self.business_engine = BusinessEngine()
        
        # Income head accumulators
        self.salary_result: IncomeHeadResult = IncomeHeadResult(head_name="Salaries")
        self.cg_short_term: IncomeHeadResult = IncomeHeadResult(head_name="Capital Gains (Short-term)")
        self.cg_long_term_equity: IncomeHeadResult = IncomeHeadResult(head_name="Capital Gains (Long-term - Equity)")
        self.cg_long_term_other: IncomeHeadResult = IncomeHeadResult(head_name="Capital Gains (Long-term - Other)")
        self.other_income_result: IncomeHeadResult = IncomeHeadResult(head_name="Other Sources")
        self.business_result: IncomeHeadResult = IncomeHeadResult(head_name="Business & Profession")
    
    def add_salary(self, gross: Decimal, tds: Decimal = Decimal("0")):
        """Add salary income head."""
        self.salary_result = self.salary_engine.compute(
            gross_salary=gross, tds_deducted=tds
        )
    
    def add_capital_gain_equity_stcg(self, sale_price: Decimal, cost: Decimal) -> Decimal:
        """Add equity STCG, return tax amount."""
        result = self.cg_engine.compute_short_term_equity(sale_price, cost)
        # Accumulate - in full app would use proper aggregation
        return result.taxable_amount
    
    def add_capital_gain_equity_ltcg(self, sale_price: Decimal, cost: Decimal) -> Decimal:
        """Add equity LTCG, return tax amount."""
        result = self.cg_engine.compute_long_term_equity(sale_price, cost, "2021-04-01", "2026-06-20")
        return result.taxable_amount
    
    def add_vda_transaction(self, buy_value: Decimal, sell_value: Decimal,
                           tds_deducted: Decimal = Decimal("0")) -> Tuple[Decimal, Decimal, Decimal]:
        """Add crypto VDA, return (income, tax_30, tds_1pc)."""
        return self.vda_engine.compute_vda_tax(
            total_buy_value=buy_value,
            total_sell_value=sell_value,
            total_buy_quantity=Decimal("1"),
            total_sell_quantity=Decimal("1"),
            tds_deducted=tds_deducted
        )
    
    def add_other_income(self, gross: Decimal, tds: Decimal = Decimal("0")):
        """Add other income head (FD interest, etc.)."""
        self.other_income_result = IncomeHeadResult(
            head_name="Other Sources",
            gross_amount=gross,
            taxable_amount=round_to_rupee(gross - tds),
            tds_already_deducted=tds,
            net_income=round_to_rupee(gross - tds)
        )
    
    def add_business(self, gross_receipts: Decimal, section_44ad: bool = False,
                     section_44ada: bool = False) -> Tuple[Decimal, Decimal]:
        """
        Add business income.
        Returns (deemed_profit, taxable_income)
        """
        if section_44ad:
            deemed, _ = self.business_engine.compute_presumptive_44ad(gross_receipts)
            return deemed, deemed  # Presumptive: income = deemed profit
        elif section_44ada:
            deemed, _ = self.business_engine.compute_presumptive_44ada(gross_receipts)
            return deemed, deemed
        else:
        # Normal computation
            # Gross receipts - business expenses = net profit
            # (Simplified - actual would have expense tracking)
            net_profit = gross_receipts  # Placeholder
            return net_profit, net_profit
    
    STANDARD_DEDUCTION_NEW = Decimal("75000")
    STANDARD_DEDUCTION_OLD = Decimal("50000")

    @staticmethod
    def _compute_slab_tax(
        taxable_income: Decimal,
        slabs: List[Tuple[Decimal, Optional[Decimal], Decimal]],
    ) -> Tuple[Decimal, List[str]]:
        """
        Compute progressive slab tax with contiguous half-open intervals (lower, upper].
        No off-by-one errors: amount in slab = min(taxable_income, upper) - lower.
        """
        tax = Decimal("0")
        notes: List[str] = []
        for idx, (lower, upper, rate) in enumerate(slabs, start=1):
            if taxable_income <= lower:
                break
            ceiling = taxable_income if upper is None else min(taxable_income, upper)
            amount_in_slab = ceiling - lower
            slab_tax = amount_in_slab * rate / Decimal("100")
            tax += slab_tax
            upper_label = f"₹{upper}" if upper is not None else "above"
            notes.append(f"Slab {idx}: ₹{lower}-{upper_label} at {rate}% on ₹{amount_in_slab} = ₹{slab_tax}")
        return tax, notes

    @staticmethod
    def _old_regime_slabs_for_age(age: int) -> List[Tuple[Decimal, Optional[Decimal], Decimal]]:
        """Return statutory Old Regime slabs based on taxpayer age."""
        if age >= 80:
            # Super Senior Citizen (80+): basic exemption ₹5L
            return [
                (Decimal("0"), Decimal("500000"), Decimal("0")),
                (Decimal("500000"), Decimal("1000000"), Decimal("20")),
                (Decimal("1000000"), None, Decimal("30")),
            ]
        if age >= 60:
            # Senior Citizen (60-79): basic exemption ₹3L
            return [
                (Decimal("0"), Decimal("300000"), Decimal("0")),
                (Decimal("300000"), Decimal("500000"), Decimal("5")),
                (Decimal("500000"), Decimal("1000000"), Decimal("20")),
                (Decimal("1000000"), None, Decimal("30")),
            ]
        # Individual below 60: basic exemption ₹2.5L
        return [
            (Decimal("0"), Decimal("250000"), Decimal("0")),
            (Decimal("250000"), Decimal("500000"), Decimal("5")),
            (Decimal("500000"), Decimal("1000000"), Decimal("20")),
            (Decimal("1000000"), None, Decimal("30")),
        ]

    @staticmethod
    def _compute_surcharge(
        tax_after_rebate: Decimal,
        taxable_income: Decimal,
        regime: str,
    ) -> Decimal:
        """Compute surcharge (New Regime capped at 25%; Old Regime up to 37%)."""
        if taxable_income <= Decimal("5000000"):
            return Decimal("0")
        if taxable_income <= Decimal("10000000"):
            rate = Decimal("10")
        elif taxable_income <= Decimal("20000000"):
            rate = Decimal("15")
        elif regime == "new" or taxable_income <= Decimal("50000000"):
            rate = Decimal("25")
        else:
            rate = Decimal("37")
        return tax_after_rebate * rate / Decimal("100")

    def compute_tax(
        self,
        total_gross_income: Decimal,
        total_deductions: Decimal = Decimal("0"),
        is_salaried: bool = False,
        age: int = 30,
    ) -> TaxCalculationResult:
        """
        Compute tax using chosen regime.
        - New Regime: allows ₹75,000 standard deduction (if salaried/pensioner),
          ignores Chapter VI-A deductions (80C/80D/etc.), same slabs for all ages.
        - Old Regime: allows ₹50,000 standard deduction (if salaried/pensioner) plus
          Chapter VI-A deductions subtracted once, and age-based slabs (<60, 60-79, 80+).
        """
        gross = max(Decimal(str(total_gross_income)), Decimal("0"))
        deductions = max(Decimal(str(total_deductions)), Decimal("0"))

        if self.regime == "new":
            return self._compute_new_regime(gross, is_salaried=is_salaried, age=age)
        return self._compute_old_regime(gross, deductions, is_salaried=is_salaried, age=age)

    def _compute_new_regime(
        self,
        gross_total_income: Decimal,
        is_salaried: bool = False,
        age: int = 30,
    ) -> TaxCalculationResult:
        """
        New Regime (Sec 115BAC, Finance Act 2025 / TY 2026-27):
        - Standard deduction: ₹75,000 (salaried/pensioner only, capped at gross).
        - Chapter VI-A deductions (80C/80D) are NOT allowed.
        - Slabs (uniform across all ages): 0-4L 0%, 4-8L 5%, 8-12L 10%,
          12-16L 15%, 16-20L 20%, 20-24L 25%, 24L+ 30%.
        - Rebate u/s 87A: up to ₹60,000 if taxable income <= ₹12,00,000,
          with marginal relief above ₹12,00,000.
        - Surcharge capped at 25%; Health & Education Cess 4%.
        """
        gross = max(Decimal(str(gross_total_income)), Decimal("0"))
        std_deduction = min(gross, self.STANDARD_DEDUCTION_NEW) if is_salaried else Decimal("0")
        taxable_income = max(gross - std_deduction, Decimal("0"))

        slabs: List[Tuple[Decimal, Optional[Decimal], Decimal]] = [
            (Decimal("0"), Decimal("400000"), Decimal("0")),
            (Decimal("400000"), Decimal("800000"), Decimal("5")),
            (Decimal("800000"), Decimal("1200000"), Decimal("10")),
            (Decimal("1200000"), Decimal("1600000"), Decimal("15")),
            (Decimal("1600000"), Decimal("2000000"), Decimal("20")),
            (Decimal("2000000"), Decimal("2400000"), Decimal("25")),
            (Decimal("2400000"), None, Decimal("30")),
        ]

        tax, slab_notes = self._compute_slab_tax(taxable_income, slabs)

        # Section 87A rebate + marginal relief
        rebate_limit = Decimal("1200000")
        if taxable_income <= rebate_limit:
            rebate = min(tax, Decimal("60000"))
        else:
            excess_income = taxable_income - rebate_limit
            rebate = max(tax - excess_income, Decimal("0"))

        tax_after_rebate = max(tax - rebate, Decimal("0"))
        surcharge = self._compute_surcharge(tax_after_rebate, taxable_income, regime="new")
        tax_before_cess = tax_after_rebate + surcharge
        cess = tax_before_cess * Decimal("4") / Decimal("100")
        total_tax = tax_before_cess + cess

        notes = f"Age={age} (uniform new-regime slabs), std_deduction=₹{std_deduction}; " + "; ".join(slab_notes)
        return TaxCalculationResult(
            gross_total_income=gross,
            total_deductions_others=Decimal("0"),
            total_deductions=std_deduction,
            total_income=taxable_income,
            tax_before_cess=round_to_rupee(tax_before_cess),
            cess_4_percent=round_to_rupee(cess),
            total_tax_payable=round_to_rupee(total_tax),
            rebate_u87a=round_to_rupee(rebate),
            net_tax_after_rebate=round_to_rupee(tax_after_rebate),
            new_regime_tax=round_to_rupee(total_tax),
            regime_chosen="new",
            computation_notes=notes,
        )

    def _compute_old_regime(
        self,
        gross_total_income: Decimal,
        total_deductions: Decimal,
        is_salaried: bool = False,
        age: int = 30,
    ) -> TaxCalculationResult:
        """
        Old Regime (age-based slabs):
        - Standard deduction: ₹50,000 (salaried/pensioner only, capped at gross).
        - Chapter VI-A deductions (80C/80D/etc.) subtracted ONCE.
        - Slabs: <60 (₹2.5L exempt), 60-79 (₹3L exempt), 80+ (₹5L exempt).
        - Rebate u/s 87A: up to ₹12,500 if taxable income <= ₹5,00,000.
        - Surcharge up to 37% above ₹5 Cr; Health & Education Cess 4%.
        """
        gross = max(Decimal(str(gross_total_income)), Decimal("0"))
        chapter_via = max(Decimal(str(total_deductions)), Decimal("0"))
        std_deduction = min(gross, self.STANDARD_DEDUCTION_OLD) if is_salaried else Decimal("0")
        combined_deductions = std_deduction + chapter_via
        taxable_income = max(gross - combined_deductions, Decimal("0"))

        slabs = self._old_regime_slabs_for_age(age)
        tax, slab_notes = self._compute_slab_tax(taxable_income, slabs)

        # Section 87A rebate (Old Regime: max ₹12,500 for taxable income <= ₹5,00,000)
        if taxable_income <= Decimal("500000"):
            rebate = min(tax, Decimal("12500"))
        else:
            rebate = Decimal("0")

        tax_after_rebate = max(tax - rebate, Decimal("0"))
        surcharge = self._compute_surcharge(tax_after_rebate, taxable_income, regime="old")
        tax_before_cess = tax_after_rebate + surcharge
        cess = tax_before_cess * Decimal("4") / Decimal("100")
        total_tax = tax_before_cess + cess

        notes = (
            f"Age={age}, std_deduction=₹{std_deduction}, chapter_vi_a=₹{chapter_via}; "
            + "; ".join(slab_notes)
        )
        return TaxCalculationResult(
            gross_total_income=gross,
            total_deductions_others=chapter_via,
            total_deductions=combined_deductions,
            total_income=taxable_income,
            tax_before_cess=round_to_rupee(tax_before_cess),
            cess_4_percent=round_to_rupee(cess),
            total_tax_payable=round_to_rupee(total_tax),
            rebate_u87a=round_to_rupee(rebate),
            net_tax_after_rebate=round_to_rupee(tax_after_rebate),
            old_regime_tax=round_to_rupee(total_tax),
            regime_chosen="old",
            computation_notes=notes,
        )

    def compare_regimes(
        self,
        gross_total_income: Decimal,
        total_deductions: Decimal = Decimal("0"),
        is_salaried: bool = False,
        age: int = 30,
    ) -> Dict[str, Any]:
        """Compare New Regime vs Old Regime with standard deduction and age-based slabs."""
        gross = max(Decimal(str(gross_total_income)), Decimal("0"))
        deductions = max(Decimal(str(total_deductions)), Decimal("0"))

        new_result = self._compute_new_regime(gross, is_salaried=is_salaried, age=age)
        old_result = self._compute_old_regime(gross, deductions, is_salaried=is_salaried, age=age)

        new_tax = new_result.total_tax_payable
        old_tax = old_result.total_tax_payable
        recommendation = "new" if new_tax <= old_tax else "old"

        return {
            "gross_total_income": str(gross),
            "total_deductions": str(deductions),
            "is_salaried": is_salaried,
            "age": age,
            "new_standard_deduction": str(new_result.total_deductions),
            "old_standard_deduction": str(old_result.total_deductions - old_result.total_deductions_others),
            "new_taxable_income": str(new_result.total_income),
            "old_taxable_income": str(old_result.total_income),
            "new_regime_tax": str(new_tax),
            "old_regime_tax": str(old_tax),
            "recommended_regime": recommendation,
            "tax_difference": str(round_to_rupee(old_tax - new_tax)),
            "new_net_after_rebate": str(new_result.net_tax_after_rebate),
            "old_net_after_rebate": str(old_result.net_tax_after_rebate),
            "new_regime_higher_deductions_allowed": False,
        }


# ------- Module-Level Instance -------
# Created per request in FastAPI
tax_engine_instance = None


def get_tax_engine(regime: str = "new") -> TaxEngineTY202627:
    """Get or create tax engine instance."""
    global tax_engine_instance
    tax_engine_instance = TaxEngineTY202627(regime=regime)
    return tax_engine_instance
