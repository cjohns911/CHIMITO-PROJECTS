"""Tests for config loader."""

import json
import os
import tempfile
import pytest

from tco_fleet.io.config_loader import load_fleet_config, load_scenario_from_dict


MINIMAL_SCENARIO = {
    "scenario_id": "test_minimal",
    "description": "Minimal test scenario",
    "vehicle_count": 5,
    "analysis_years": 5,
    "vehicle_spec": {
        "vehicle_id": "test_bev",
        "display_name": "Test BEV",
        "vehicle_type": "sedan",
        "drivetrain": "bev",
        "msrp_usd": 40000,
        "efficiency_mpkwh": 3.5,
        "electric_fraction": 1.0,
        "gvwr_lbs": 4000
    },
    "acquisition": {"msrp_usd": 40000},
    "energy": {"annual_miles": 12000, "electricity_rate_per_kwh": 0.12},
    "tax_incentives": {"federal_ev_tax_credit_usd": 7500}
}

MINIMAL_CONFIG = {
    "fleet_name": "Test Fleet",
    "discount_rate": 0.08,
    "scenarios": [MINIMAL_SCENARIO]
}


class TestLoadScenarioFromDict:
    def test_builds_scenario(self):
        scenario = load_scenario_from_dict(MINIMAL_SCENARIO)
        assert scenario.scenario_id == "test_minimal"
        assert scenario.vehicle_count == 5
        assert scenario.analysis_years == 5

    def test_vehicle_spec_populated(self):
        scenario = load_scenario_from_dict(MINIMAL_SCENARIO)
        assert scenario.vehicle_spec.msrp_usd == 40000.0
        assert scenario.vehicle_spec.efficiency_mpkwh == 3.5

    def test_defaults_applied(self):
        defaults = {"energy": {"annual_miles": 20000}}
        scenario = load_scenario_from_dict(MINIMAL_SCENARIO, defaults=defaults)
        # Override should not take precedence since scenario has explicit annual_miles
        assert scenario.energy.annual_miles == 12000


class TestLoadFleetConfig:
    def test_loads_from_file(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(MINIMAL_CONFIG, f)
            tmp_path = f.name
        try:
            config = load_fleet_config(tmp_path)
            assert config.fleet_name == "Test Fleet"
            assert len(config.scenarios) == 1
            assert config.discount_rate == 0.08
        finally:
            os.unlink(tmp_path)

    def test_scenario_accessible_by_id(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(MINIMAL_CONFIG, f)
            tmp_path = f.name
        try:
            config = load_fleet_config(tmp_path)
            scenario = config.get_scenario("test_minimal")
            assert scenario is not None
            assert scenario.scenario_id == "test_minimal"
        finally:
            os.unlink(tmp_path)

    def test_missing_scenario_returns_none(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(MINIMAL_CONFIG, f)
            tmp_path = f.name
        try:
            config = load_fleet_config(tmp_path)
            assert config.get_scenario("nonexistent") is None
        finally:
            os.unlink(tmp_path)
