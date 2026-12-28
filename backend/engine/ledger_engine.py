"""
TaxVault India - Ledger & Presumptive Engine
============================================
Presumptive taxation (Sec 58 / 44AD/44ADA) + Double-Entry Trial Balance,
P&L & Balance Sheet. All Decimal arithmetic - NO float.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict


# ------- Rounding -------
def round_to_rupee(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def round_down_rupee(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_DOWN)


# ------- Data Classes -------

@dataclass
class TrialBalanceEntry:
    """Double-entry bookkeeping entry."""
    account: str
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")
    narration: str = ""


@dataclass
class LedgerEntry:
    """General ledger entry."""
    date: str
    account: str
    description: str
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")
    voucher_type: str = ""  # "Payment", "Receipt", "Journal"


@dataclass
class ProfitLossStatement:
    """P&L Statement for a period."""
    period: str
    gross_revenue: Decimal = Decimal("0")
    total_expenses: Decimal = Decimal("0")
    net_profit: Decimal = Decimal("0")
    operating_profit: Decimal = Decimal("0")
    notes: str = ""


@dataclass
class BalanceSheet:
    """Balance Sheet as on date."""
    as_on_date: str
    assets: Decimal = Decimal("0")
    liabilities: Decimal = Decimal("0")
    capital: Decimal = Decimal("0")
    equity: Decimal = Decimal("0")


# ------- Presumptive Taxation Engine -------

class PresumptiveEngine:
    """Sec 44AD, 44ADA, 44AE presumptive taxation."""
    
    # Limits
    LIMIT_44AD = Decimal("20000000")  # ₹2 crore
    LIMIT_44ADA = Decimal("5000000")   # ₹50 lakh
    LIMIT_44AE = None  # Per vehicle, specified
    
    # Deemed profit rates
    RATE_44AD = Decimal("8")  # 8% of turnover
    RATE_44AD_DIGITAL = Decimal("7")  # 7% for digital payments
    RATE_44ADA = Decimal("50")  # 50% of gross receipts
    
    def compute_44ad_deemed_profit(self, gross_receipts: Decimal) -> Tuple[Decimal, Decimal]:
        """
        Sec 44AD: Presumptive taxation for businesses.
        - Turnover ≤ ₹2 crore
        - Deemed profit: 8% of turnover (7% for digital/aap)
        - No books of account required if complying
        """
        
        if gross_receipts > self.LIMIT_44AD:
            raise ValueError(f"Turnover exceeds ₹2 crore limit for Sec 44AD")
        
        # Assume mixed payment mode - use 8% (standard)
        # In production: check % of digital payments vs total
        deemed_profit = gross_receipts * self.RATE_44AD / Decimal("100")
        
        return round_to_rupee(deemed_profit), round_to_rupee(gross_receipts)
    
    def compute_44ada_deemed_profit(self, gross_receipts: Decimal) -> Tuple[Decimal, Decimal]:
        """
        Sec 44ADA: Presumptive taxation for professionals.
        - Gross receipts ≤ ₹50 lakh
        - Deemed profit: 50% of gross receipts
        """
        
        if gross_receipts > self.LIMIT_44ADA:
            raise ValueError(f"Gross receipts exceed ₹50 lakh limit for Sec 44ADA")
        
        deemed_profit = gross_receipts * self.RATE_44ADA / Decimal("100")
        
        return round_to_rupee(deemed_profit), round_to_rupee(gross_receipts)
    
    def verify_44ad_eligibility(self, gross_receipts: Decimal, 
                                is_digital: bool = False) -> Dict[str, Any]:
        """
        Verify eligibility for Sec 44AD presumptive scheme.
        Returns eligibility status and deemed profit.
        """
        
        eligible = gross_receipts <= self.LIMIT_44AD
        rate = self.RATE_44AD_DIGITAL if is_digital else self.RATE_44AD
        deemed = gross_receipts * rate / Decimal("100")
        
        return {
            "eligible": eligible,
            "turnover": str(round_to_rupee(gross_receipts)),
            "limit": str(round_to_rupee(self.LIMIT_44AD)),
            "deemed_profit_rate": f"{rate}%",
            "deemed_profit": str(round_to_rupee(deemed)),
            "is_digital_payments": is_digital,
        }
    
    def verify_44ada_eligibility(self, gross_receipts: Decimal) -> Dict[str, Any]:
        """
        Verify eligibility for Sec 44ADA presumptive scheme.
        """
        
        eligible = gross_receipts <= self.LIMIT_44ADA
        deemed = gross_receipts * self.RATE_44ADA / Decimal("100")
        
        return {
            "eligible": eligible,
            "gross_receipts": str(round_to_rupee(gross_receipts)),
            "limit": str(round_to_rupee(self.LIMIT_44ADA)),
            "deemed_profit_rate": f"{self.RATE_44ADA}%",
            "deemed_profit": str(round_to_rupee(deemed)),
        }


# ------- Double-Entry Bookkeeping -------

class DoubleEntryLedger:
    """Double-entry bookkeeping with Trial Balance, P&L & Balance Sheet."""
    
    def __init__(self):
        self.ledger: List[LedgerEntry] = []
        self.accounts: Dict[str, Decimal] = {}  # account_name -> balance (positive = debit, negative = credit)
    
    def add_entry(self, entry: LedgerEntry):
        """Add a ledger entry and update account balances."""
        self.ledger.append(entry)
        
        # Update account balances
        # Debit increases asset/expense accounts
        # Credit increases liability/income accounts
        
        debit_account = entry.debit if entry.debit > Decimal("0") else Decimal("0")
        credit_account = entry.credit if entry.credit > Decimal("0") else Decimal("0")
        
        # Simple: track net per account
        if entry.debit > Decimal("0"):
            self.accounts[entry.account] = self.accounts.get(entry.account, Decimal("0")) + entry.debit
        if entry.credit > Decimal("0"):
            self.accounts[entry.account] = self.accounts.get(entry.account, Decimal("0")) - entry.credit
    
    def get_trial_balance(self) -> Tuple[Decimal, Decimal]:
        """
        Get Trial Balance.
        Returns (total_debits, total_credits).
        Should balance: total_debits == total_credits
        """
        total_debits = sum(e.debit for e in self.ledger)
        total_credits = sum(e.credit for e in self.ledger)
        return total_debits, total_credits
    
    def get_profit_loss(self, period: str = "FY 2026-27") -> ProfitLossStatement:
        """
        Compute P&L from ledger entries.
        Gross Revenue = Total income (credit entries to income accounts)
        Total Expenses = Total expenses (debit entries to expense accounts)
        Net Profit = Gross Revenue - Total Expenses
        """
        
        # Simplified: classify accounts
        # In production: proper account classification
        
        total_income = Decimal("0")
        total_expenses = Decimal("0")
        
        for entry in self.ledger:
            if entry.credit > Decimal("0"):
                # Income/credit entries
                total_income += entry.credit
            if entry.debit > Decimal("0"):
                # Expense/debit entries
                # Check if this looks like an expense account
                total_expenses += entry.debit
        
        net_profit = total_income - total_expenses
        
        return ProfitLossStatement(
            period=period,
            gross_revenue=round_to_rupee(total_income),
            total_expenses=round_to_rupee(total_expenses),
            net_profit=round_to_rupee(max(net_profit, Decimal("0"))),
            operating_profit=round_to_rupee(max(net_profit - Decimal("0"), Decimal("0"))),
        )
    
    def get_balance_sheet(self, as_on_date: str = "") -> BalanceSheet:
        """
        Get Balance Sheet from account balances.
        Assets = Liabilities + Equity
        """
        
        # Classify accounts into assets, liabilities, equity
        assets_total = Decimal("0")
        liabilities_total = Decimal("0")
        equity_total = Decimal("0")
        
        for account, balance in self.accounts.items():
            # Simple heuristics - in production: proper account chart
            if account.lower() in ["cash", "bank", "debtor", "inventory", "fixed asset"]:
                assets_total += balance if balance > 0 else Decimal("0")
            elif account.lower() in ["loan", "payable", "credit card", "overdraft"]:
                liabilities_total += abs(balance) if balance < 0 else Decimal("0")
            elif account.lower() in ["capital", "owner's equity", "retained earnings"]:
                equity_total += balance if balance > 0 else Decimal("0")
        
        return BalanceSheet(
            as_on_date=as_on_date or "",
            assets=round_to_rupee(assets_total),
            liabilities=round_to_rupee(liabilities_total),
            capital=round_to_rupee(equity_total),
            equity=round_to_rupee(equity_total),
        )


# ------- Module-Level Instance -------
ledger_engine_instance = None


def get_ledger_engine() -> DoubleEntryLedger:
    """Get or create ledger engine instance."""
    global ledger_engine_instance
    if ledger_engine_instance is None:
        ledger_engine_instance = DoubleEntryLedger()
    return ledger_engine_instance
