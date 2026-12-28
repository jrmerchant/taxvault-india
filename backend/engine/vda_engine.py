"""
TaxVault India - Crypto/VDA Engine
==================================
30% flat tax + 1% TDS (Sec 393 / 194S) reconciliation + Schedule VDA builder.
All arithmetic uses Python Decimal - NO float.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict


# ------- Rounding Helpers -------
def round_to_rupee(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ------- Data Classes -------

@dataclass
class VDATransaction:
    """Individual VDA (Crypto) transaction."""
    exchange: str
    coin: str
    trade_type: str  # "buy" or "sell"
    quantity: Decimal  # amount of coin
    price_inr: Decimal  # price per coin in INR
    inr_value: Decimal  # quantity * price (total consideration)
    fee_inr: Decimal = Decimal("0")
    tds_deducted: Decimal = Decimal("0")
    tds_section: str = "Section 194S"
    acquisition_date: Optional[str] = None
    disposal_date: Optional[str] = None
    holding_period_days: Optional[int] = None
    is_long_term: bool = False  # VDA: always short-term (no indexation benefit)


@dataclass
class VDATaxResult:
    """VDA tax computation result."""
    total_buy_value: Decimal = Decimal("0")
    total_sell_value: Decimal = Decimal("0")
    total_vda_income: Decimal = Decimal("0")  # sell - buy (gains only)
    total_tds_deducted: Decimal = Decimal("0")
    tax_at_30_percent: Decimal = Decimal("0")
    net_tax_payable: Decimal = Decimal("0")
    tds_refund_or_additional: Decimal = Decimal("0")
    schedule_vda_built: bool = False


# ------- VDA Engine -------

class VDAEngine:
    """Virtual Digital Assets taxation engine."""
    
    # Sec 194S TDS threshold: ₹50,000 in a financial year
    TDS_THRESHOLD = Decimal("50000")
    # TDS rate: 1% on sale consideration (if above threshold)
    TDS_RATE = Decimal("1")
    # VDA flat tax rate: 30%
    VDA_TAX_RATE = Decimal("30")
    
    def __init__(self):
        self.transactions: List[VDATransaction] = []
    
    def add_transaction(self, txn: VDATransaction):
        """Add a VDA transaction."""
        self.transactions.append(txn)
    
    def compute_all(self) -> VDATaxResult:
        """
        Compute complete VDA tax liability.
        Steps:
        1. Separate buys and sells
        2. Compute VDA income (gains only, no loss set-off)
        3. Apply 30% flat tax
        4. Compute 1% TDS on sales (> ₹50,000)
        5. Net tax = 30% - TDS
        """
        
        total_buy_value = Decimal("0")
        total_sell_value = Decimal("0")
        total_tds = Decimal("0")
        
        # Separate buy and sell transactions
        buys = [t for t in self.transactions if t.trade_type == "buy"]
        sells = [t for t in self.transactions if t.trade_type == "sell"]
        
        # Compute total buy value (FIFO: first-in-first-out for matching)
        # Simplified: just sum all buy values
        for txn in buys:
            total_buy_value += txn.inr_value
        
        # Compute total sell value
        for txn in sells:
            total_sell_value += txn.inr_value
            total_tds += txn.tds_deducted
        
        # VDA income = Sell consideration - Cost of acquisition
        # Per Finance Act 2026: Only gains are taxable
        # Losses from VDA cannot be set off or carried forward
        vda_income = max(total_sell_value - total_buy_value, Decimal("0"))
        
        # 30% flat tax on VDA income
        tax_at_30 = vda_income * self.VDA_TAX_RATE / Decimal("100")
        
        # 1% TDS on sale consideration if > ₹50,000 in FY
        # TDS is deducted at the time of sale
        tds_on_sale = Decimal("0")
        if total_sell_value > self.TDS_THRESHOLD:
            # TDS = 1% of sale consideration, capped at VDA income
            tds_on_sale = min(
                total_sell_value * self.TDS_RATE / Decimal("100"),
                vda_income  # TDS cannot exceed taxable income
            )
        
        # Net tax payable
        # If TDS deducted > tax liability, refund; else additional tax
        net_tax = tax_at_30 - total_tds - tds_on_sale
        net_tax = max(net_tax, Decimal("0"))  # Can't be negative in this calc
        
        # Additional tax refundable / payable
        tds_refund_or_additional = total_tds + tds_on_sale - tax_at_30
        tds_refund_or_additional = max(tds_refund_or_additional, Decimal("0"))
        
        # Build Schedule VDA data (simplified)
        schedule_vda_built = len(self.transactions) > 0
        
        return VDATaxResult(
            total_buy_value=round_to_rupee(total_buy_value),
            total_sell_value=round_to_rupee(total_sell_value),
            total_vda_income=round_to_rupee(vda_income),
            total_tds_deducted=round_to_rupee(total_tds),
            tax_at_30_percent=round_to_rupee(tax_at_30),
            net_tax_payable=round_to_rupee(net_tax),
            tds_refund_or_additional=round_to_rupee(tds_refund_or_additional),
            schedule_vda_built=schedule_vda_built,
        )
    
    def compute_tds_liability(self, sale_value: Decimal) -> Decimal:
        """
        Compute 1% TDS liability on a single VDA sale transaction.
        Mandatory if total sales > ₹50,000 in FY.
        """
        if sale_value > self.TDS_THRESHOLD:
            return round_to_rupee(sale_value * self.TDS_RATE / Decimal("100"))
        return Decimal("0")
    
    def compute_tax_on_income(self, vda_income: Decimal) -> Decimal:
        """
        Compute 30% flat tax on VDA income.
        No deductions allowed (no expenditure, no indexation).
        """
        return round_to_rupee(vda_income * self.VDA_TAX_RATE / Decimal("100"))
    
    def verify_tds_compliance(self, total_sales: Decimal, 
                             total_tds_deducted: Decimal) -> Dict[str, Any]:
        """
        Verify Sec 194S compliance.
        Returns compliance status and any shortfall/excess.
        """
        
        tds_required = self.compute_tds_liability(total_sales)
        tds_shortfall = max(tds_required - total_tds_deducted, Decimal("0"))
        tds_excess = max(total_tds_deducted - tds_required, Decimal("0"))
        
        compliance = {
            "total_sales": str(round_to_rupee(total_sales)),
            "tds_required_1pc": str(tds_required),
            "total_tds_deducted": str(total_tds_deducted),
            "compliant": total_tds_deducted >= tds_required,
            "tds_shortfall": str(tds_shortfall) if tds_shortfall > 0 else "0",
            "tds_excess": str(tds_excess) if tds_excess > 0 else "0",
            "status": "COMPLIANT" if total_tds_deducted >= tds_required else "NON-COMPLIANT",
            "action_required": f"Pay additional ₹{tds_shortfall} TDS" if tds_shortfall > 0 
                           else f"Claim refund ₹{tds_excess}" if tds_excess > 0 
                           else "No action required",
        }
        
        return compliance


# ------- Module-Level Instance -------
vda_engine_instance = None


def get_vda_engine() -> VDAEngine:
    """Get or create VDA engine instance."""
    global vda_engine_instance
    if vda_engine_instance is None:
        vda_engine_instance = VDAEngine()
    return vda_engine_instance
VDEOF