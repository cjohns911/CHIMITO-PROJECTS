"""Insurance cost calculator."""

from ..models.costs import InsuranceParams


class InsuranceCalculator:
    """Computes annual insurance premium for a single vehicle."""

    def __init__(self, params: InsuranceParams):
        self.params = params

    def year_cost(self, year: int) -> float:
        premium = (
            self.params.first_year_annual_premium_usd
            * (1 + self.params.annual_premium_escalation_rate) ** (year - 1)
            * (1 - self.params.premium_discount_fleet_pct)
        )
        return premium
