"""Acquisition cost calculator."""

from ..models.costs import AcquisitionParams, FinancingParams, TaxIncentiveParams
from ..models.vehicle import VehicleSpec


class AcquisitionCalculator:
    """Computes net vehicle acquisition cost after incentives."""

    def __init__(
        self,
        params: AcquisitionParams,
        vehicle: VehicleSpec,
        tax_incentives: TaxIncentiveParams,
        financing: FinancingParams = None,
    ):
        self.params = params
        self.vehicle = vehicle
        self.tax = tax_incentives
        self._financing_method = financing.method if financing else "loan"
        self._down_payment_pct = financing.down_payment_pct if financing else 0.20

    # ------------------------------------------------------------------
    # Gross price (before incentives)
    # ------------------------------------------------------------------
    @property
    def gross_price(self) -> float:
        return self.params.gross_price

    # ------------------------------------------------------------------
    # Year-1 incentives that reduce the acquisition cost at purchase
    # ------------------------------------------------------------------
    @property
    def federal_ev_credit(self) -> float:
        if not self.vehicle.is_electric:
            return 0.0
        return self.tax.federal_ev_tax_credit_usd

    @property
    def state_rebate(self) -> float:
        if not self.vehicle.is_electric:
            return 0.0
        return self.tax.state_rebate_usd

    @property
    def utility_rebate(self) -> float:
        if not self.vehicle.is_electric:
            return 0.0
        return self.tax.utility_rebate_per_vehicle_usd

    @property
    def total_incentives_at_purchase(self) -> float:
        return self.federal_ev_credit + self.state_rebate + self.utility_rebate

    # ------------------------------------------------------------------
    # Net acquisition cost (depreciable basis for tax purposes)
    # ------------------------------------------------------------------
    @property
    def net_acquisition_cost(self) -> float:
        """Gross price minus direct purchase incentives."""
        return max(0.0, self.gross_price - self.total_incentives_at_purchase)

    @property
    def down_payment(self) -> float:
        if self._financing_method == "cash":
            return self.net_acquisition_cost
        return self.net_acquisition_cost * self._down_payment_pct

    @property
    def financed_amount(self) -> float:
        return max(0.0, self.net_acquisition_cost - self.down_payment)

    def year_cost(self, year: int) -> float:
        """Year-1 = down payment (or full cash); subsequent years = 0."""
        if year == 1:
            return self.net_acquisition_cost if self._financing_method == "cash" else self.down_payment
        return 0.0
