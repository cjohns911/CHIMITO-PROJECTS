"""Fleet scenario and config models."""

from dataclasses import dataclass, field
from typing import List, Optional

from .vehicle import VehicleSpec
from .costs import (
    AcquisitionParams, FinancingParams, EnergyParams,
    ChargingInfraParams, MaintenanceParams, InsuranceParams,
    DepreciationParams, TaxIncentiveParams,
)


@dataclass
class FleetScenario:
    scenario_id: str
    description: str
    vehicle_spec: VehicleSpec
    vehicle_count: int = 1
    analysis_years: int = 8
    start_year: int = 2024

    # Cost parameters
    acquisition: AcquisitionParams = field(default_factory=AcquisitionParams)
    financing: FinancingParams = field(default_factory=FinancingParams)
    energy: EnergyParams = field(default_factory=EnergyParams)
    charging_infra: ChargingInfraParams = field(default_factory=ChargingInfraParams)
    maintenance: MaintenanceParams = field(default_factory=MaintenanceParams)
    insurance: InsuranceParams = field(default_factory=InsuranceParams)
    depreciation: DepreciationParams = field(default_factory=DepreciationParams)
    tax_incentives: TaxIncentiveParams = field(default_factory=TaxIncentiveParams)

    # Link to a comparison (ICE) scenario for delta calculations
    comparison_scenario_id: Optional[str] = None

    def __post_init__(self):
        if not 1 <= self.analysis_years <= 15:
            raise ValueError(f"analysis_years must be between 1 and 15, got {self.analysis_years}")
        if self.vehicle_count < 1:
            raise ValueError(f"vehicle_count must be >= 1, got {self.vehicle_count}")

        # Override acquisition MSRP from vehicle spec if not explicitly set
        if self.acquisition.msrp_usd == 0.0:
            self.acquisition.msrp_usd = self.vehicle_spec.msrp_usd


@dataclass
class FleetConfig:
    fleet_name: str
    scenarios: List[FleetScenario]
    discount_rate: float = 0.08      # WACC / cost of capital for NPV
    inflation_rate: float = 0.03
    currency: str = "USD"
    output_dir: str = "./output"

    def get_scenario(self, scenario_id: str) -> Optional[FleetScenario]:
        return next((s for s in self.scenarios if s.scenario_id == scenario_id), None)
