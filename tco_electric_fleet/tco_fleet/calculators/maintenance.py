"""Maintenance cost calculator."""

import math

from ..models.costs import MaintenanceParams
from ..models.vehicle import VehicleSpec, DrivetrainType


class MaintenanceCalculator:
    """Computes annual maintenance costs for a single vehicle."""

    def __init__(self, params: MaintenanceParams, vehicle: VehicleSpec, annual_miles: float):
        self.params = params
        self.vehicle = vehicle
        self.annual_miles = annual_miles

    def _base_cost_per_mile(self) -> tuple[float, float]:
        """Return (scheduled_cpm, unscheduled_cpm) based on drivetrain."""
        dt = self.vehicle.drivetrain
        if dt == DrivetrainType.BEV:
            return self.params.ev_scheduled_cost_per_mile, self.params.ev_unscheduled_cost_per_mile
        elif dt in (DrivetrainType.ICE_GASOLINE, DrivetrainType.ICE_DIESEL, DrivetrainType.CNG):
            return self.params.ice_scheduled_cost_per_mile, self.params.ice_unscheduled_cost_per_mile
        else:
            # PHEV / HEV: weighted blend by electric_fraction
            ef = self.vehicle.electric_fraction
            sched = (
                ef * self.params.ev_scheduled_cost_per_mile
                + (1 - ef) * self.params.ice_scheduled_cost_per_mile
            )
            unsched = (
                ef * self.params.ev_unscheduled_cost_per_mile
                + (1 - ef) * self.params.ice_unscheduled_cost_per_mile
            )
            return sched, unsched

    def scheduled_maintenance(self, year: int) -> float:
        sched_cpm, _ = self._base_cost_per_mile()
        escalated = sched_cpm * (1 + self.params.annual_maintenance_escalation_rate) ** (year - 1)
        return self.annual_miles * escalated

    def unscheduled_maintenance(self, year: int) -> float:
        _, unsched_cpm = self._base_cost_per_mile()
        escalated = unsched_cpm * (1 + self.params.annual_maintenance_escalation_rate) ** (year - 1)
        return self.annual_miles * escalated

    def tire_replacements(self, year: int) -> float:
        """Cost of tires replaced during `year` based on cumulative mileage crossings."""
        interval = self.params.tire_replacement_interval_miles
        if interval <= 0:
            return 0.0
        cum_end = year * self.annual_miles
        cum_start = (year - 1) * self.annual_miles
        events = math.floor(cum_end / interval) - math.floor(cum_start / interval)
        return events * self.params.tire_replacement_cost_usd

    def battery_replacement(self, year: int) -> float:
        if (
            self.params.battery_replacement_cost_usd is not None
            and self.params.battery_replacement_year == year
        ):
            return self.params.battery_replacement_cost_usd
        return 0.0

    def year_cost(self, year: int) -> dict:
        sched = self.scheduled_maintenance(year)
        unsched = self.unscheduled_maintenance(year)
        tires = self.tire_replacements(year)
        battery = self.battery_replacement(year)
        total = sched + unsched + tires + battery
        return {
            "scheduled": sched,
            "unscheduled": unsched,
            "tires": tires,
            "battery": battery,
            "total": total,
        }
