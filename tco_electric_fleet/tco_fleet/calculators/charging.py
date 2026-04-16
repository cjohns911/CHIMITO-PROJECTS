"""Charging infrastructure (EVSE) cost calculator."""

from ..models.costs import ChargingInfraParams, TaxIncentiveParams
from ..models.vehicle import VehicleSpec


class ChargingCalculator:
    """Computes per-vehicle-share EVSE capital and operating costs."""

    def __init__(
        self,
        params: ChargingInfraParams,
        vehicle: VehicleSpec,
        tax_incentives: TaxIncentiveParams,
        vehicle_count: int,
    ):
        self.params = params
        self.vehicle = vehicle
        self.tax = tax_incentives
        self.vehicle_count = max(1, vehicle_count)

    # ------------------------------------------------------------------
    # Capital costs (one-time, Year 1)
    # ------------------------------------------------------------------
    @property
    def l2_hardware_cost(self) -> float:
        return self.params.l2_charger_count_per_vehicle * self.params.l2_charger_unit_cost_usd

    @property
    def l2_install_cost(self) -> float:
        return self.params.l2_charger_count_per_vehicle * self.params.l2_installation_cost_usd

    @property
    def dcfc_hardware_cost(self) -> float:
        return self.params.dcfc_charger_count_per_vehicle * self.params.dcfc_charger_unit_cost_usd

    @property
    def dcfc_install_cost(self) -> float:
        return self.params.dcfc_charger_count_per_vehicle * self.params.dcfc_installation_cost_usd

    @property
    def utility_upgrade_per_vehicle(self) -> float:
        """Shared utility service upgrade divided equally across fleet."""
        return self.params.utility_upgrade_cost_usd / self.vehicle_count

    @property
    def gross_evse_capex(self) -> float:
        return (
            self.l2_hardware_cost
            + self.l2_install_cost
            + self.dcfc_hardware_cost
            + self.dcfc_install_cost
            + self.utility_upgrade_per_vehicle
        )

    @property
    def federal_charger_credit(self) -> float:
        if not self.vehicle.is_electric:
            return 0.0
        credit = self.gross_evse_capex * self.tax.federal_charger_credit_pct
        cap = self.tax.federal_charger_credit_cap_usd / self.vehicle_count
        return min(credit, cap)

    @property
    def state_charger_rebate_per_vehicle(self) -> float:
        if not self.vehicle.is_electric:
            return 0.0
        return self.tax.state_charger_rebate_usd

    @property
    def net_evse_capex(self) -> float:
        """Depreciable basis after credits/rebates."""
        return max(
            0.0,
            self.gross_evse_capex
            - self.federal_charger_credit
            - self.state_charger_rebate_per_vehicle,
        )

    # ------------------------------------------------------------------
    # Annual amortization (straight-line over useful life)
    # ------------------------------------------------------------------
    def capex_amortized(self, year: int) -> float:
        life = self.params.charger_useful_life_years
        if year < 1 or year > life:
            return 0.0
        return self.net_evse_capex / life

    # ------------------------------------------------------------------
    # Annual operating costs
    # ------------------------------------------------------------------
    def annual_maintenance(self) -> float:
        hardware_cost = self.l2_hardware_cost + self.dcfc_hardware_cost
        return hardware_cost * self.params.charger_annual_maintenance_pct

    def annual_network_fees(self) -> float:
        total_chargers = (
            self.params.l2_charger_count_per_vehicle
            + self.params.dcfc_charger_count_per_vehicle
        )
        return total_chargers * self.params.network_fee_per_charger_year

    def opex(self) -> float:
        return self.annual_maintenance() + self.annual_network_fees()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def year_cost(self, year: int) -> dict:
        if not self.vehicle.is_electric:
            return {"capex": 0.0, "opex": 0.0, "total": 0.0, "incentives": 0.0}
        capex = self.capex_amortized(year)
        opex = self.opex()
        incentives = (self.federal_charger_credit + self.state_charger_rebate_per_vehicle) if year == 1 else 0.0
        return {
            "capex": capex,
            "opex": opex,
            "total": capex + opex,
            "incentives": incentives,
        }
