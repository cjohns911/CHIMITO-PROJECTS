"""JSON configuration loader: merges user scenario files with defaults."""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..models.vehicle import VehicleSpec, VehicleType, DrivetrainType
from ..models.costs import (
    AcquisitionParams, FinancingParams, EnergyParams,
    ChargingInfraParams, MaintenanceParams, InsuranceParams,
    DepreciationParams, TaxIncentiveParams,
)
from ..models.fleet import FleetScenario, FleetConfig

# Path to bundled defaults
_DEFAULTS_DIR = Path(__file__).parent.parent.parent / "configs" / "defaults"


def _load_json(path: str | Path) -> dict:
    with open(path, "r") as f:
        return json.load(f)


def _deep_merge(base: dict, override: dict) -> dict:
    """Recursively merge `override` into `base`. Override wins on conflicts."""
    result = dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def _load_defaults() -> dict:
    defaults: dict = {}
    cost_file = _DEFAULTS_DIR / "cost_assumptions.json"
    if cost_file.exists():
        defaults = _load_json(cost_file)
    return defaults


def _build_vehicle_spec(data: dict) -> VehicleSpec:
    return VehicleSpec.from_dict(data)


def _build_dataclass(cls, data: dict):
    """Instantiate a dataclass from a dict, ignoring unknown keys."""
    import dataclasses
    valid_fields = {f.name for f in dataclasses.fields(cls)}
    filtered = {k: v for k, v in data.items() if k in valid_fields}
    return cls(**filtered)


def load_scenario_from_dict(raw: dict, defaults: Optional[dict] = None) -> FleetScenario:
    """Build a FleetScenario from a raw dict (merged with defaults)."""
    if defaults:
        raw = _deep_merge(defaults, raw)

    vehicle_spec = _build_vehicle_spec(raw["vehicle_spec"])

    acquisition = _build_dataclass(AcquisitionParams, raw.get("acquisition", {}))
    # Default MSRP from vehicle spec if not in acquisition block
    if acquisition.msrp_usd == 0.0:
        acquisition.msrp_usd = vehicle_spec.msrp_usd

    financing = _build_dataclass(FinancingParams, raw.get("financing", {}))
    energy = _build_dataclass(EnergyParams, raw.get("energy", {}))
    charging = _build_dataclass(ChargingInfraParams, raw.get("charging_infra", {}))
    maintenance = _build_dataclass(MaintenanceParams, raw.get("maintenance", {}))
    insurance = _build_dataclass(InsuranceParams, raw.get("insurance", {}))
    depreciation = _build_dataclass(DepreciationParams, raw.get("depreciation", {}))
    tax = _build_dataclass(TaxIncentiveParams, raw.get("tax_incentives", {}))

    return FleetScenario(
        scenario_id=raw["scenario_id"],
        description=raw.get("description", ""),
        vehicle_spec=vehicle_spec,
        vehicle_count=raw.get("vehicle_count", 1),
        analysis_years=raw.get("analysis_years", 8),
        start_year=raw.get("start_year", 2024),
        acquisition=acquisition,
        financing=financing,
        energy=energy,
        charging_infra=charging,
        maintenance=maintenance,
        insurance=insurance,
        depreciation=depreciation,
        tax_incentives=tax,
        comparison_scenario_id=raw.get("comparison_scenario_id"),
    )


def load_fleet_config(path: str) -> FleetConfig:
    """Load a fleet configuration JSON file and return a FleetConfig."""
    raw = _load_json(path)
    defaults = _load_defaults()

    scenarios: List[FleetScenario] = []
    for scenario_raw in raw.get("scenarios", []):
        merged = _deep_merge(defaults, scenario_raw)
        scenarios.append(load_scenario_from_dict(merged))

    return FleetConfig(
        fleet_name=raw.get("fleet_name", "Fleet"),
        scenarios=scenarios,
        discount_rate=raw.get("discount_rate", 0.08),
        inflation_rate=raw.get("inflation_rate", 0.03),
        currency=raw.get("currency", "USD"),
        output_dir=raw.get("output_dir", "./output"),
    )


def load_vehicle_types(path: Optional[str] = None) -> List[VehicleSpec]:
    """Load the vehicle types catalog."""
    p = Path(path) if path else (_DEFAULTS_DIR / "vehicle_types.json")
    data = _load_json(p)
    return [VehicleSpec.from_dict(v) for v in data.get("vehicles", [])]
