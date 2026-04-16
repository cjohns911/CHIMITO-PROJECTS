"""Energy cost calculator: electricity and fuel."""

from typing import Dict

from ..models.costs import EnergyParams
from ..models.vehicle import VehicleSpec, DrivetrainType
from ..utils.constants import CO2_KG_PER_GALLON_GASOLINE, CO2_KG_PER_GALLON_DIESEL


class EnergyCalculator:
    """Computes annual energy costs and CO2 emissions for a single vehicle."""

    def __init__(self, params: EnergyParams, vehicle: VehicleSpec):
        self.params = params
        self.vehicle = vehicle

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _elec_rate(self, year: int) -> float:
        return self.params.electricity_rate_per_kwh * (
            1 + self.params.annual_electricity_escalation_rate
        ) ** (year - 1)

    def _fuel_rate(self, year: int) -> float:
        return self.params.fuel_price_per_gallon * (
            1 + self.params.annual_fuel_escalation_rate
        ) ** (year - 1)

    def _public_rate(self, year: int) -> float:
        return self.params.public_charging_cost_per_kwh * (
            1 + self.params.annual_electricity_escalation_rate
        ) ** (year - 1)

    # ------------------------------------------------------------------
    # EV energy calculations
    # ------------------------------------------------------------------
    def _ev_kwh_per_year(self) -> float:
        """Total kWh needed at the wall (including charging losses)."""
        if not self.vehicle.efficiency_mpkwh:
            return 0.0
        kwh_at_battery = self.params.annual_miles / self.vehicle.efficiency_mpkwh
        return kwh_at_battery / self.params.charging_efficiency_pct

    def _ev_depot_kwh(self) -> float:
        return self._ev_kwh_per_year() * (1 - self.params.public_charging_fraction)

    def _ev_public_kwh(self) -> float:
        return self._ev_kwh_per_year() * self.params.public_charging_fraction

    def ev_depot_cost(self, year: int) -> float:
        return self._ev_depot_kwh() * self._elec_rate(year)

    def ev_demand_charge(self, year: int) -> float:
        """Estimate peak demand charge (rough: assume 7.2 kW L2 charger, 20h/day usage)."""
        if self.params.demand_charge_per_kw_month == 0:
            return 0.0
        # Peak kW = charger power rating (onboard charger or 7.2 kW default)
        peak_kw = self.vehicle.onboard_charger_kw or 7.2
        return peak_kw * self.params.demand_charge_per_kw_month * 12

    def ev_public_cost(self, year: int) -> float:
        return self._ev_public_kwh() * self._public_rate(year)

    def ev_total_energy_cost(self, year: int) -> float:
        return self.ev_depot_cost(year) + self.ev_demand_charge(year) + self.ev_public_cost(year)

    # ------------------------------------------------------------------
    # ICE energy calculations
    # ------------------------------------------------------------------
    def _ice_gallons_per_year(self) -> float:
        if not self.vehicle.efficiency_mpg:
            return 0.0
        return self.params.annual_miles / self.vehicle.efficiency_mpg

    def ice_fuel_cost(self, year: int) -> float:
        return self._ice_gallons_per_year() * self._fuel_rate(year)

    # ------------------------------------------------------------------
    # CO2 emissions
    # ------------------------------------------------------------------
    def _ev_co2_kg(self) -> float:
        depot_kwh = self._ev_depot_kwh()
        return depot_kwh * self.params.grid_carbon_gco2_per_kwh / 1000.0

    def _ice_co2_kg(self) -> float:
        gallons = self._ice_gallons_per_year()
        if self.vehicle.drivetrain == DrivetrainType.ICE_DIESEL:
            return gallons * CO2_KG_PER_GALLON_DIESEL
        return gallons * CO2_KG_PER_GALLON_GASOLINE

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def year_cost(self, year: int) -> Dict[str, float]:
        """Returns dict with cost breakdown and CO2 for one year."""
        drivetrain = self.vehicle.drivetrain
        ef = self.vehicle.electric_fraction

        if drivetrain == DrivetrainType.BEV:
            depot = self.ev_depot_cost(year)
            demand = self.ev_demand_charge(year)
            public = self.ev_public_cost(year)
            co2 = self._ev_co2_kg()
            return {
                "depot": depot,
                "demand": demand,
                "public": public,
                "total": depot + demand + public,
                "co2_kg": co2,
            }

        elif drivetrain in (DrivetrainType.ICE_GASOLINE, DrivetrainType.ICE_DIESEL, DrivetrainType.CNG):
            fuel = self.ice_fuel_cost(year)
            co2 = self._ice_co2_kg()
            return {
                "depot": fuel,
                "demand": 0.0,
                "public": 0.0,
                "total": fuel,
                "co2_kg": co2,
            }

        elif drivetrain in (DrivetrainType.PHEV, DrivetrainType.HEV):
            # Blend EV and ICE costs by electric_fraction
            ev_depot = self.ev_depot_cost(year) * ef
            ev_demand = self.ev_demand_charge(year) * ef
            ev_public = self.ev_public_cost(year) * ef
            ice_fuel = self.ice_fuel_cost(year) * (1 - ef)
            ev_co2 = self._ev_co2_kg() * ef
            ice_co2 = self._ice_co2_kg() * (1 - ef)
            total = ev_depot + ev_demand + ev_public + ice_fuel
            return {
                "depot": ev_depot + ice_fuel,
                "demand": ev_demand,
                "public": ev_public,
                "total": total,
                "co2_kg": ev_co2 + ice_co2,
            }

        return {"depot": 0.0, "demand": 0.0, "public": 0.0, "total": 0.0, "co2_kg": 0.0}
