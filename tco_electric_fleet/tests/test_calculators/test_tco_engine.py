"""Integration tests for TCOEngine."""

import pytest
from tco_fleet.models.vehicle import VehicleSpec, VehicleType, DrivetrainType
from tco_fleet.models.costs import (
    AcquisitionParams, FinancingParams, EnergyParams,
    ChargingInfraParams, MaintenanceParams, InsuranceParams,
    DepreciationParams, TaxIncentiveParams,
)
from tco_fleet.models.fleet import FleetScenario
from tco_fleet.calculators.tco_engine import TCOEngine


def make_bev_scenario(vehicle_count=1, analysis_years=5) -> FleetScenario:
    vehicle = VehicleSpec(
        vehicle_id="test_sedan_bev",
        display_name="Test Sedan BEV",
        vehicle_type=VehicleType.SEDAN,
        drivetrain=DrivetrainType.BEV,
        msrp_usd=45000.0,
        battery_capacity_kwh=82.0,
        epa_range_miles=270.0,
        efficiency_mpkwh=3.5,
        electric_fraction=1.0,
        gvwr_lbs=4500.0,
        warranty_battery_years=8,
        warranty_battery_miles=100000,
        charger_level_max="DCFC",
        onboard_charger_kw=11.5,
    )
    return FleetScenario(
        scenario_id="test_bev",
        description="Test BEV scenario",
        vehicle_spec=vehicle,
        vehicle_count=vehicle_count,
        analysis_years=analysis_years,
        acquisition=AcquisitionParams(msrp_usd=45000.0),
        financing=FinancingParams(method="loan", down_payment_pct=0.20, loan_term_months=60, annual_interest_rate=0.065),
        energy=EnergyParams(electricity_rate_per_kwh=0.12, annual_miles=15000),
        charging_infra=ChargingInfraParams(),
        maintenance=MaintenanceParams(),
        insurance=InsuranceParams(first_year_annual_premium_usd=2400.0),
        depreciation=DepreciationParams(method="macrs_5"),
        tax_incentives=TaxIncentiveParams(federal_ev_tax_credit_usd=7500.0),
    )


def make_ice_scenario(vehicle_count=1, analysis_years=5) -> FleetScenario:
    vehicle = VehicleSpec(
        vehicle_id="test_sedan_ice",
        display_name="Test Sedan ICE",
        vehicle_type=VehicleType.SEDAN,
        drivetrain=DrivetrainType.ICE_GASOLINE,
        msrp_usd=28000.0,
        efficiency_mpg=32.0,
        electric_fraction=0.0,
        gvwr_lbs=3800.0,
        warranty_powertrain_years=3,
        warranty_powertrain_miles=36000,
    )
    return FleetScenario(
        scenario_id="test_ice",
        description="Test ICE scenario",
        vehicle_spec=vehicle,
        vehicle_count=vehicle_count,
        analysis_years=analysis_years,
        acquisition=AcquisitionParams(msrp_usd=28000.0),
        financing=FinancingParams(method="loan", down_payment_pct=0.20, loan_term_months=60, annual_interest_rate=0.065),
        energy=EnergyParams(fuel_price_per_gallon=3.60, annual_miles=15000),
        charging_infra=ChargingInfraParams(l2_charger_count_per_vehicle=0.0, utility_upgrade_cost_usd=0.0),
        maintenance=MaintenanceParams(),
        insurance=InsuranceParams(first_year_annual_premium_usd=2200.0),
        depreciation=DepreciationParams(method="macrs_5"),
        tax_incentives=TaxIncentiveParams(federal_ev_tax_credit_usd=0.0, state_rebate_usd=0.0),
    )


class TestTCOEngine:
    def test_yearly_breakdown_length(self):
        scenario = make_bev_scenario(analysis_years=8)
        engine = TCOEngine(scenario)
        result = engine.compute()
        assert len(result.yearly_breakdown) == 8

    def test_cumulative_increases(self):
        scenario = make_bev_scenario(analysis_years=5)
        engine = TCOEngine(scenario)
        result = engine.compute()
        cumulative = [l.cumulative_per_vehicle for l in result.yearly_breakdown]
        for i in range(1, len(cumulative)):
            assert cumulative[i] > cumulative[i - 1]

    def test_fleet_total_is_n_times_per_vehicle(self):
        n = 10
        scenario = make_bev_scenario(vehicle_count=n, analysis_years=5)
        engine = TCOEngine(scenario)
        result = engine.compute()
        for line in result.yearly_breakdown:
            assert line.fleet_total_cost == pytest.approx(line.per_vehicle_total * n, rel=1e-6)

    def test_total_tco_matches_sum(self):
        scenario = make_bev_scenario(analysis_years=6)
        engine = TCOEngine(scenario)
        result = engine.compute()
        summed = sum(l.per_vehicle_total for l in result.yearly_breakdown)
        assert result.total_tco_per_vehicle == pytest.approx(summed, rel=1e-6)

    def test_npv_less_than_nominal(self):
        scenario = make_bev_scenario(analysis_years=8)
        engine = TCOEngine(scenario, discount_rate=0.08)
        result = engine.compute()
        assert result.npv_tco_per_vehicle < result.total_tco_per_vehicle

    def test_co2_positive_for_bev(self):
        scenario = make_bev_scenario(analysis_years=5)
        engine = TCOEngine(scenario)
        result = engine.compute()
        assert result.total_co2_kg > 0

    def test_ev_incentives_reduce_cost(self):
        """Year-1 incentives (EV credit + charger credit) should appear in tax_incentives_applied."""
        scenario = make_bev_scenario(analysis_years=3)
        engine = TCOEngine(scenario)
        result = engine.compute()
        year1_incentives = result.yearly_breakdown[0].tax_incentives_applied
        assert year1_incentives >= 7500.0  # at least federal EV credit

    def test_ice_no_evse_cost(self):
        """ICE vehicles should have zero EVSE costs."""
        scenario = make_ice_scenario(analysis_years=5)
        engine = TCOEngine(scenario)
        result = engine.compute()
        for line in result.yearly_breakdown:
            assert line.charging_infra_total == pytest.approx(0.0)

    def test_levelized_cost_per_mile_positive(self):
        scenario = make_bev_scenario(analysis_years=5)
        engine = TCOEngine(scenario)
        result = engine.compute()
        assert result.levelized_cost_per_mile > 0

    def test_invalid_analysis_years(self):
        with pytest.raises(ValueError):
            make_bev_scenario(analysis_years=20)


class TestComparison:
    def test_comparison_produces_delta(self):
        bev = make_bev_scenario(analysis_years=8)
        ice = make_ice_scenario(analysis_years=8)
        bev_engine = TCOEngine(bev, discount_rate=0.08)
        ice_engine = TCOEngine(ice, discount_rate=0.08)
        comp = bev_engine.compare(ice_engine)
        assert comp.tco_delta_per_vehicle != 0.0

    def test_ev_lower_co2(self):
        bev = make_bev_scenario(analysis_years=8)
        ice = make_ice_scenario(analysis_years=8)
        bev_engine = TCOEngine(bev)
        ice_engine = TCOEngine(ice)
        comp = bev_engine.compare(ice_engine)
        assert comp.lifetime_co2_savings_kg > 0

    def test_break_even_within_window_or_none(self):
        bev = make_bev_scenario(analysis_years=8)
        ice = make_ice_scenario(analysis_years=8)
        bev_engine = TCOEngine(bev)
        ice_engine = TCOEngine(ice)
        comp = bev_engine.compare(ice_engine)
        if comp.break_even_year is not None:
            assert 1 <= comp.break_even_year <= 8
