"""Tax and incentive calculator."""

from ..models.costs import TaxIncentiveParams
from ..models.vehicle import VehicleSpec


class TaxIncentivesCalculator:
    """Tracks and applies tax credits, rebates, and incentives year by year."""

    def __init__(
        self,
        params: TaxIncentiveParams,
        vehicle: VehicleSpec,
        net_acquisition_cost: float,
        evse_gross_capex: float,
        annual_miles: float,
    ):
        self.params = params
        self.vehicle = vehicle
        self.net_cost = net_acquisition_cost
        self.evse_capex = evse_gross_capex
        self.annual_miles = annual_miles

    # ------------------------------------------------------------------
    # Year-1: purchase-time credits (reduce cash outflow)
    # ------------------------------------------------------------------
    @property
    def federal_ev_credit(self) -> float:
        if not self.vehicle.is_electric:
            return 0.0
        return self.params.federal_ev_tax_credit_usd

    @property
    def state_vehicle_rebate(self) -> float:
        if not self.vehicle.is_electric:
            return 0.0
        return self.params.state_rebate_usd

    @property
    def utility_vehicle_rebate(self) -> float:
        if not self.vehicle.is_electric:
            return 0.0
        return self.params.utility_rebate_per_vehicle_usd

    @property
    def evse_federal_credit(self) -> float:
        if not self.vehicle.is_electric:
            return 0.0
        return min(
            self.evse_capex * self.params.federal_charger_credit_pct,
            self.params.federal_charger_credit_cap_usd,
        )

    @property
    def evse_state_rebate(self) -> float:
        if not self.vehicle.is_electric:
            return 0.0
        return self.params.state_charger_rebate_usd

    # ------------------------------------------------------------------
    # §179 immediate expensing (Year 1 tax deduction)
    # ------------------------------------------------------------------
    @property
    def section_179_deduction(self) -> float:
        deductible = min(
            self.net_cost * self.params.section_179_deduction_pct,
            self.params.section_179_annual_limit_usd,
        )
        return deductible * self.params.corporate_tax_rate  # cash tax saving

    # ------------------------------------------------------------------
    # Annual: carbon credit revenue (if applicable)
    # ------------------------------------------------------------------
    def carbon_credit_revenue(self, annual_co2_savings_kg: float) -> float:
        if self.params.carbon_credit_value_per_tonne == 0:
            return 0.0
        return (annual_co2_savings_kg / 1000.0) * self.params.carbon_credit_value_per_tonne

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def year_cost(self, year: int, co2_savings_kg: float = 0.0) -> dict:
        """Return dict of incentive amounts (positive = benefit received)."""
        if year == 1:
            vehicle_incentives = (
                self.federal_ev_credit
                + self.state_vehicle_rebate
                + self.utility_vehicle_rebate
            )
            evse_incentives = self.evse_federal_credit + self.evse_state_rebate
            s179 = self.section_179_deduction
            carbon = self.carbon_credit_revenue(co2_savings_kg)
            total = vehicle_incentives + evse_incentives + s179 + carbon
            return {
                "vehicle_incentives": vehicle_incentives,
                "evse_incentives": evse_incentives,
                "section_179_tax_saving": s179,
                "carbon_credits": carbon,
                "total": total,
            }
        else:
            carbon = self.carbon_credit_revenue(co2_savings_kg)
            return {
                "vehicle_incentives": 0.0,
                "evse_incentives": 0.0,
                "section_179_tax_saving": 0.0,
                "carbon_credits": carbon,
                "total": carbon,
            }
