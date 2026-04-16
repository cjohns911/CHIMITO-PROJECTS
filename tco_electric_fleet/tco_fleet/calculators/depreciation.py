"""Depreciation calculator: MACRS 5-year, 7-year, straight-line, or custom."""

from typing import List, Optional

from ..models.costs import DepreciationParams
from ..utils.constants import MACRS_5_RATES, MACRS_7_RATES


class DepreciationCalculator:
    """Computes book depreciation, tax depreciation, and residual value per year."""

    def __init__(
        self,
        params: DepreciationParams,
        net_acquisition_cost: float,
        analysis_years: int,
        tax_incentives_params=None,  # TaxIncentiveParams
    ):
        self.params = params
        self.net_cost = net_acquisition_cost
        self.analysis_years = analysis_years
        self.tax = tax_incentives_params

        self._tax_schedule = self._build_tax_schedule()
        self._book_schedule = self._build_book_schedule()

    # ------------------------------------------------------------------
    # Tax depreciation schedule
    # ------------------------------------------------------------------
    def _build_tax_schedule(self) -> List[float]:
        """Build year-by-year tax depreciation amounts."""
        method = self.params.method
        bonus_pct = getattr(self.tax, "bonus_depreciation_pct", 0.0) if self.tax else 0.0
        corp_rate = getattr(self.tax, "corporate_tax_rate", 0.21) if self.tax else 0.21

        # Bonus depreciation reduces the MACRS depreciable basis
        bonus_amount = self.net_cost * bonus_pct
        macrs_basis = self.net_cost - bonus_amount

        if method == "macrs_5":
            rates = MACRS_5_RATES
        elif method == "macrs_7":
            rates = MACRS_7_RATES
        elif method == "straight_line":
            salvage = self.net_cost * self.params.salvage_value_pct
            annual = (self.net_cost - salvage) / self.analysis_years
            return [annual] * self.analysis_years
        elif method == "custom" and self.params.custom_schedule:
            # custom_schedule is a list of retained value fractions; derive annual amounts
            sched = self.params.custom_schedule
            annual_dep = []
            prev_value = self.net_cost
            for frac in sched[: self.analysis_years]:
                cur_value = self.net_cost * frac
                annual_dep.append(max(0.0, prev_value - cur_value))
                prev_value = cur_value
            # Pad with zeros if analysis_years > len(sched)
            while len(annual_dep) < self.analysis_years:
                annual_dep.append(0.0)
            return annual_dep
        else:
            rates = MACRS_5_RATES  # fallback

        schedule: List[float] = []
        for i, rate in enumerate(rates):
            year_dep = macrs_basis * rate
            if i == 0:
                year_dep += bonus_amount  # bonus depreciation in year 1
            schedule.append(year_dep)

        # Pad/truncate to analysis_years
        while len(schedule) < self.analysis_years:
            schedule.append(0.0)
        return schedule[: self.analysis_years]

    # ------------------------------------------------------------------
    # Book depreciation schedule (straight-line, for P&L reporting)
    # ------------------------------------------------------------------
    def _build_book_schedule(self) -> List[float]:
        salvage = self.net_cost * self.params.salvage_value_pct
        annual = (self.net_cost - salvage) / self.analysis_years
        return [annual] * self.analysis_years

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def tax_depreciation(self, year: int) -> float:
        if year < 1 or year > len(self._tax_schedule):
            return 0.0
        return self._tax_schedule[year - 1]

    def book_depreciation(self, year: int) -> float:
        if year < 1 or year > len(self._book_schedule):
            return 0.0
        return self._book_schedule[year - 1]

    def tax_shield(self, year: int) -> float:
        """Tax cash benefit of depreciation deduction."""
        corp_rate = getattr(self.tax, "corporate_tax_rate", 0.21) if self.tax else 0.21
        return self.tax_depreciation(year) * corp_rate

    def residual_book_value(self, year: int) -> float:
        """Book value remaining at end of year."""
        cumulative_dep = sum(self._book_schedule[:year])
        return max(0.0, self.net_cost - cumulative_dep)

    def year_cost(self, year: int) -> dict:
        return {
            "book_depreciation": self.book_depreciation(year),
            "tax_depreciation": self.tax_depreciation(year),
            "tax_shield": self.tax_shield(year),
            "residual_book_value": self.residual_book_value(year),
        }
