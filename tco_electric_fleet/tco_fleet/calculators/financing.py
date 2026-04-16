"""Financing cost calculator: loan, lease, or cash."""

from typing import Dict, List, Tuple

from ..models.costs import FinancingParams
from ..utils.financial import loan_schedule, yearly_loan_summary


class FinancingCalculator:
    """Computes annual financing costs for a single vehicle."""

    def __init__(self, params: FinancingParams, net_acquisition_cost: float):
        self.params = params
        self.net_cost = net_acquisition_cost
        self._schedule: List[Tuple[float, float, float, float]] = []
        self._build_schedule()

    def _build_schedule(self):
        if self.params.method == "loan":
            financed = self.net_cost * (1 - self.params.down_payment_pct)
            self._schedule = loan_schedule(
                principal=financed,
                annual_rate=self.params.annual_interest_rate,
                term_months=self.params.loan_term_months,
            )
        elif self.params.method == "lease":
            # Money-factor lease: compute equivalent monthly payment
            cap_cost = self.net_cost
            residual = self.net_cost * self.params.residual_value_pct
            term = self.params.loan_term_months
            mf = self.params.money_factor or (self.params.annual_interest_rate / 24)
            monthly_dep = (cap_cost - residual) / term
            monthly_finance = (cap_cost + residual) * mf
            monthly_payment = monthly_dep + monthly_finance
            # Build a simplified flat schedule (no principal repayment—vehicle returned)
            self._schedule = [
                (monthly_payment, 0.0, monthly_payment, cap_cost) for _ in range(term)
            ]
        # cash: no schedule needed

    def year_summary(self, year: int) -> Dict[str, float]:
        """Return dict with payment, principal, interest, balance for the year."""
        if self.params.method == "cash":
            return {"payment": 0.0, "principal": 0.0, "interest": 0.0, "balance": 0.0}

        total_months = len(self._schedule)
        loan_years = total_months // 12

        if year > loan_years:
            return {"payment": 0.0, "principal": 0.0, "interest": 0.0, "balance": 0.0}

        pmt, prin, interest, balance = yearly_loan_summary(self._schedule, year)
        return {
            "payment": pmt,
            "principal": prin,
            "interest": interest,
            "balance": balance,
        }

    def annual_payment(self, year: int) -> float:
        return self.year_summary(year)["payment"]

    def annual_interest(self, year: int) -> float:
        return self.year_summary(year)["interest"]

    def annual_principal(self, year: int) -> float:
        return self.year_summary(year)["principal"]

    def end_balance(self, year: int) -> float:
        return self.year_summary(year)["balance"]
