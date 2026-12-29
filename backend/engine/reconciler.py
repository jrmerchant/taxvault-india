"""
TaxVault India - 3-Way Reconciliation Engine
============================================
Compares AIS vs Form 26AS vs Bank/Crypto transactions
to identify discrepancies and compute accurate tax liability.

State machine for discrepancy resolution.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, asdict
import json

# ------- Rounding -------
def round_to_rupee(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ------- Data Classes -------

@dataclass
class DiscrepancyRecord:
    """Single discrepancy record between data sources."""
    id: str
    source1: str  # e.g., "AIS"
    source2: str  # e.g., "26AS"
    entity_type: str  # e.g., "salary", "capital_gain", "vda"
    entity_id: str  # PAN or transaction ID
    description1: str  # What source1 says
    description2: str  # What source2 says
    amount1: Decimal  # Amount from source1
    amount2: Decimal  # Amount from source2
    discrepancy_type: str  # "amount_mismatch", "missing", "extra", etc.
    status: str  # "pending", "resolved", "ignored"
    resolved_amount: Decimal = Decimal("0")
    resolution_notes: str = ""
    created_at: str = ""  # ISO timestamp
    resolved_at: str = ""


@dataclass
class ReconciliationResult:
    """Complete reconciliation output."""
    total_ais_amount: Decimal = Decimal("0")
    total_26as_amount: Decimal = Decimal("0")
    total_bank_amount: Decimal = Decimal("0")
    total_vda_amount: Decimal = Decimal("0")
    
    # Discrepancy summaries
    total_discrepancies: int = 0
    resolved_discrepancies: int = 0
    pending_discrepancies: int = 0
    ignored_discrepancies: int = 0
    
    # Amounts
    total_discrepancy_amount: Decimal = Decimal("0")
    resolved_amount: Decimal = Decimal("0")
    
    # Per-entity breakdown
    salary_discrepancies: Decimal = Decimal("0")
    cg_discrepancies: Decimal = Decimal("0")
    vda_discrepancies: Decimal = Decimal("0")
    other_discrepancies: Decimal = Decimal("0")
    
    # Recommendations
    recommendations: List[str] = None
    
    def __post_init__(self):
        if self.recommendations is None:
            self.recommendations = []


@dataclass
class AISRecord:
    """AIS (Annual Information Statement) record."""
    pan: str
    financial_year: str
    section_code: str
    description: str
    amount: Decimal
    nature_code: str
    status: str  # "default", "corrected", "deleted"


@dataclass
class Form26ASRecord:
    """Form 26AS tax credit record."""
    pan: str
    assessee: str
    financial_year: str
    section: str
    amount: Decimal
    deductee_name: str
    trr_number: str = ""
    date: str = ""


@dataclass
class BankRecord:
    """Bank statement record."""
    transaction_date: str
    transaction_type: str  # "CREDIT", "DEBIT"
    description: str
    amount: Decimal
    balance_after: Decimal


# ------- Reconciliation Engine -------

class ReconciliationEngine:
    """3-way reconciliation: AIS vs 26AS vs Bank/Crypto."""
    
    def __init__(self):
        self.discrepancies: List[DiscrepancyRecord] = []
        self.ais_records: List[AISRecord] = []
        self.form26as_records: List[Form26ASRecord] = []
        self.bank_records: List[BankRecord] = []
        self.vda_transactions: List[Dict] = []
    
    def add_ais_record(self, record: AISRecord):
        """Add AIS record to reconciliation pool."""
        self.ais_records.append(record)
    
    def add_26as_record(self, record: Form26ASRecord):
        """Add Form 26AS record to reconciliation pool."""
        self.form26as_records.append(record)
    
    def add_bank_record(self, record: BankRecord):
        """Add bank statement record."""
        self.bank_records.append(record)
    
    def add_vda_transaction(self, txn: Dict):
        """Add VDA/crypto transaction."""
        self.vda_transactions.append(txn)
    
    def _compare_amounts(self, a: Decimal, b: Decimal, tolerance: Decimal = Decimal("1")) -> bool:
        """Compare two Decimal amounts within tolerance."""
        diff = abs(a - b)
        return diff <= tolerance
    
    def reconcile_salary(self) -> List[DiscrepancyRecord]:
        """
        Reconcile salary income between AIS, 26AS, and bank salary credits.
        Identifies mismatches in TDS, gross salary, or payer name.
        """
        discrepancies = []
        
        # Build lookup by PAN + section
        ais_salary = [r for r in self.ais_records 
                      if r.section_code in ["SAL", "Salary"]]
        cg_salary_26as = [r for r in self.form26as_records 
                          if "Salary" in r.section or r.section == "192"]
        
        for ais in ais_salary:
            # Find matching 26AS entry by PAN and payer
            matching_26as = [r for r in cg_salary_26as 
                             if r.pan == ais.pan]
            
            for rec_26as in matching_26as:
                key = f"salary_{ais.pan}_{ais.section_code}_{rec_26as.section}"
                
                amount_match = self._compare_amounts(ais.amount, rec_26as.amount)
                status = "resolved" if amount_match else "pending"
                
                disc = DiscrepancyRecord(
                    id=key,
                    source1="AIS",
                    source2="Form 26AS",
                    entity_type="salary",
                    entity_id=ais.pan,
                    description1=f"AIS: {ais.description} - ₹{ais.amount}",
                    description2=f"26AS: {rec_26as.deductee_name} - ₹{rec_26as.amount} ({rec_26as.section})",
                    amount1=ais.amount,
                    amount2=rec_26as.amount,
                    discrepancy_type="amount_mismatch" if not amount_match else "matched",
                    status=status,
                    created_at=self._iso_now(),
                )
                discrepancies.append(disc)
                self.discrepancies.append(disc)
        
        return discrepancies
    
    def reconcile_capital_gains(self) -> List[DiscrepancyRecord]:
        """
        Reconcile capital gains between AIS, 26AS, and computed gains.
        Critical for LTCG/STCG accuracy.
        """
        discrepancies = []
        
        # AIS capital gains
        ais_cg = [r for r in self.ais_records 
                  if r.section_code in ["CG", "Capital Gain"]]
        
        # 26AS TDS on capital gains
        as26as_cg = [r for r in self.form26as_records 
                     if r.section in ["194L", "194A", "Capital Gains"]]
        
        for ais_rec in ais_cg:
            matching_26as = [r for r in as26as_cg if r.pan == ais_rec.pan]
            
            for rec_26as in matching_26as:
                key = f"cg_{ais_rec.pan}_{ais_rec.section_code}_{rec_26as.section}"
                
                amount_match = self._compare_amounts(ais_rec.amount, rec_26as.amount)
                
                disc = DiscrepancyRecord(
                    id=key,
                    source1="AIS",
                    source2="Form 26AS",
                    entity_type="capital_gains",
                    entity_id=ais_rec.pan,
                    description1=f"AIS: {ais_rec.description} - ₹{ais_rec.amount}",
                    description2=f"26AS: TDS {rec_26as.section} - ₹{rec_26as.amount}",
                    amount1=ais_rec.amount,
                    amount2=rec_26as.amount,
                    discrepancy_type="amount_mismatch" if not amount_match else "matched",
                    status="pending" if not amount_match else "resolved",
                    created_at=self._iso_now(),
                )
                discrepancies.append(disc)
                self.discrepancies.append(disc)
        
        return discrepancies
    
    def reconcile_vda(self) -> List[DiscrepancyRecord]:
        """
        Reconcile crypto/VDA transactions between reported and AIS/26AS.
        VDA: 30% flat tax + 1% TDS under Sec 194S.
        """
        discrepancies = []
        
        total_vda_buy = sum((Decimal(str(t.get("inr_value", "0"))) for t in self.vda_transactions), Decimal("0"))
        total_vda_sell = sum(Decimal(str(t.get("inr_value", "0"))) for t in self.vda_transactions 
                            if t.get("trade_type") == "sell")
        
        # AIS may not yet have VDA entries (new for FY 2025-26)
        ais_vda = [r for r in self.ais_records 
                   if r.section_code in ["VDA", "Crypto"]]
        
        # 26AS VDA TDS
        as26as_vda = [r for r in self.form26as_records 
                      if "194S" in r.section or "VDA" in r.section.upper()]
        
        # Compare reported VDA income
        for txn in self.vda_transactions:
            sell_val = Decimal(str(txn.get("inr_value", "0")))
            buy_val = Decimal(str(txn.get("price_inr", "0")) * Decimal(str(txn.get("quantity", "0"))))
            
            # Check if TDS was deducted
            tds_deducted = Decimal(str(txn.get("tds_deducted", "0")))
            
            # Look for matching 26AS entry
            matching_26as = [r for r in as26as_vda 
                             if abs(Decimal(str(r.amount)) - tds_deducted) < Decimal("1")]
            
            for rec_26as in matching_26as:
                key = f"vda_{txn.get('exchange','unknown')}_{txn.get('coin','unknown')}"
                
                # VDA income = sell - buy (only gains)
                vda_income = max(sell_val - buy_val, Decimal("0"))
                
                # Expected TDS @ 1% on sale consideration (if > ₹50,000)
                tds_expected = min(sell_val * Decimal("1") / Decimal("100"), vda_income)
                
                amount_match = self._compare_amounts(tds_deducted, tds_expected)
                
                disc = DiscrepancyRecord(
                    id=key,
                    source1="Crypto Transaction",
                    source2="Form 26AS (TDS)",
                    entity_type="vda",
                    entity_id=txn.get("pan", "unknown"),
                    description1=f"{txn.get('coin','?')}: Buy ₹{buy_val}, Sell ₹{sell_val}, Income ₹{vda_income}",
                    description2=f"26AS TDS Sec 194S: ₹{rec_26as.amount} ({rec_26as.section})",
                    amount1=tds_deducted,
                    amount2=tds_expected,
                    discrepancy_type="tds_mismatch" if not amount_match else "matched",
                    status="pending" if not amount_match else "resolved",
                    created_at=self._iso_now(),
                )
                discrepancies.append(disc)
                self.discrepancies.append(disc)
        
        # Also check for VDA transactions not in 26AS at all
        if not any(d.entity_type == "vda" and d.id.startswith(f"vda_{txn.get('exchange','unknown')}") 
                   for d in discrepancies for txn in self.vda_transactions):
            # Missing disclosure
            disc = DiscrepancyRecord(
                id="vda_missing_disclosure",
                source1="Crypto Transaction",
                source2="Form 26AS",
                entity_type="vda",
                entity_id="all",
                description1=f"{len(self.vda_transactions)} VDA transactions recorded",
                description2="No VDA entries in Form 26AS",
                amount1=total_vda_sell,
                amount2=Decimal("0"),
                discrepancy_type="missing",
                status="pending",
                created_at=self._iso_now(),
            )
            discrepancies.append(disc)
            self.discrepancies.append(disc)
        
        return discrepancies
    
    def reconcile_all(self) -> ReconciliationResult:
        """
        Run full 3-way reconciliation.
        Returns ReconciliationResult with all summaries.
        """
        
        # Run all reconciliation strands
        self.reconcile_salary()
        self.reconcile_capital_gains()
        self.reconcile_vda()
        
        # Compute summaries
        total_ais = sum((r.amount for r in self.ais_records), Decimal("0"))
        total_26as = sum((r.amount for r in self.form26as_records), Decimal("0"))
        
        # Bank amounts (from bank records)
        total_bank = sum((r.amount for r in self.bank_records if r.transaction_type == "CREDIT"), Decimal("0"))
        total_vda = sum((Decimal(str(t.get("inr_value", "0"))) for t in self.vda_transactions), Decimal("0"))
        
        # Discrepancy counts by status
        resolved = [d for d in self.discrepancies if d.status == "resolved"]
        pending = [d for d in self.discrepancies if d.status == "pending"]
        ignored = [d for d in self.discrepancies if d.status == "ignored"]
        
        # Discrepancy amounts
        disc_amounts = [abs(d.amount1 - d.amount2) for d in self.discrepancies 
                       if d.discrepancy_type == "amount_mismatch"]
        total_disc_amount = sum(disc_amounts) if disc_amounts else Decimal("0")
        
        # Per-type discrepancies
        salary_disc = sum((abs(d.amount1 - d.amount2) for d in self.discrepancies if d.entity_type == "salary" and d.discrepancy_type == "amount_mismatch"), Decimal("0"))
        cg_disc = sum((abs(d.amount1 - d.amount2) for d in self.discrepancies if d.entity_type == "capital_gains" and d.discrepancy_type == "amount_mismatch"), Decimal("0"))
        vda_disc = sum((abs(d.amount1 - d.amount2) for d in self.discrepancies if d.entity_type == "vda" and d.discrepancy_type == "tds_mismatch"), Decimal("0"))
        
        # Recommendations
        recommendations = self._generate_recommendations()
        
        result = ReconciliationResult(
            total_ais_amount=round_to_rupee(total_ais),
            total_26as_amount=round_to_rupee(total_26as),
            total_bank_amount=round_to_rupee(total_bank),
            total_vda_amount=round_to_rupee(total_vda),
            total_discrepancies=len(self.discrepancies),
            resolved_discrepancies=len(resolved),
            pending_discrepancies=len(pending),
            ignored_discrepancies=len(ignored),
            total_discrepancy_amount=round_to_rupee(total_disc_amount),
            resolved_amount=round_to_rupee(sum((abs(d.resolved_amount) for d in resolved), Decimal("0"))),
            salary_discrepancies=round_to_rupee(salary_disc),
            cg_discrepancies=round_to_rupee(cg_disc),
            vda_discrepancies=round_to_rupee(vda_disc),
            other_discrepancies=round_to_rupee(total_disc_amount - salary_disc - cg_disc - vda_disc),
            recommendations=recommendations,
        )
        
        return result
    
    def _generate_recommendations(self) -> List[str]:
        """Generate actionable recommendations based on discrepancies."""
        recs = []
        
        pending = [d for d in self.discrepancies if d.status == "pending"]
        
        if not pending:
            recs.append("✅ All discrepancies resolved. No action required.")
        else:
            tds_issues = [d for d in pending if d.discrepancy_type == "tds_mismatch"]
            if tds_issues:
                recs.append(f"🔍 {len(tds_issues)} TDS discrepancy(s) found - verify 1% Sec 194S TDS on VDA transactions")
            
            amount_mismatches = [d for d in pending if d.discrepancy_type == "amount_mismatch"]
            if amount_mismatches:
                recs.append(f"📊 {len(amount_mismatches)} amount mismatch(es) - cross-verify with issuing entities")
            
            missing = [d for d in pending if d.discrepancy_type == "missing"]
            if missing:
                recs.append(f"⚠️ {len(missing)} missing entry(s) - may need to file corrected ITR or disclose")
            
            recs.append("💡 Review all pending discrepancies before finalizing ITR submission")
        
        # VDA specific
        vda_pending = [d for d in pending if d.entity_type == "vda"]
        if vda_pending:
            total_vda_income = sum(
                max(Decimal(str(t.get("inr_value", "0"))) - Decimal(str(t.get("price_inr", "0"))) * Decimal(str(t.get("quantity", "0"))), 
                    Decimal("0")) for t in self.vda_transactions if t.get("trade_type") == "sell"
            )
            if total_vda_income > Decimal("50000"):
                recs.append(f"⚠️ Total VDA sell value exceeds ₹50,000 - 1% Sec 194S TDS is mandatory")
        
        return recs
    
    @staticmethod
    def _iso_now() -> str:
        """Return current ISO format timestamp."""
        from datetime import datetime, timezone
        return datetime.now(timezone.utc).isoformat()


# ------- Module-Level Instance -------
reconciler_instance = None


def get_reconciler() -> ReconciliationEngine:
    """Get or create reconciliation engine instance."""
    global reconciler_instance
    if reconciler_instance is None:
        reconciler_instance = ReconciliationEngine()
    return reconciler_instance
