"""Cost parameter dataclasses for all TCO categories."""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class AcquisitionParams:
    msrp_usd: float
    negotiated_discount_pct: float = 0.0        # e.g. 0.03 for 3% off MSRP
    dealer_fees_usd: float = 500.0
    destination_charge_usd: float = 1200.0
    upfitting_usd: float = 0.0                  # fleet-specific equipment additions

    @property
    def gross_price(self) -> float:
        return (
            self.msrp_usd * (1 - self.negotiated_discount_pct)
            + self.dealer_fees_usd
            + self.destination_charge_usd
            + self.upfitting_usd
        )


@dataclass
class FinancingParams:
    method: str = "loan"                        # "loan", "lease", "cash"
    down_payment_pct: float = 0.20
    loan_term_months: int = 60
    annual_interest_rate: float = 0.065
    residual_value_pct: float = 0.50            # % of MSRP at end of term
    money_factor: Optional[float] = None        # lease money factor (if method="lease")


@dataclass
class EnergyParams:
    # EV
    electricity_rate_per_kwh: float = 0.12
    demand_charge_per_kw_month: float = 12.0    # commercial demand charge
    charging_efficiency_pct: float = 0.88       # wall-to-battery (AC losses)
    annual_electricity_escalation_rate: float = 0.02
    public_charging_fraction: float = 0.10      # fraction of kWh from public DCFC
    public_charging_cost_per_kwh: float = 0.35  # public DCFC rate

    # ICE / PHEV
    fuel_price_per_gallon: float = 3.60
    annual_fuel_escalation_rate: float = 0.03

    # Usage
    annual_miles: float = 15000.0

    # ESG: grid carbon intensity (US average ~386 g CO2/kWh EPA 2023)
    grid_carbon_gco2_per_kwh: float = 386.0


@dataclass
class ChargingInfraParams:
    # Level 2 (depot)
    l2_charger_count_per_vehicle: float = 1.0
    l2_charger_unit_cost_usd: float = 1500.0
    l2_installation_cost_usd: float = 3000.0

    # DC Fast Charger (optional fleet depot)
    dcfc_charger_count_per_vehicle: float = 0.0
    dcfc_charger_unit_cost_usd: float = 50000.0
    dcfc_installation_cost_usd: float = 20000.0

    # Utility service upgrade (one-time, shared across fleet)
    utility_upgrade_cost_usd: float = 10000.0

    # Lifecycle
    charger_useful_life_years: int = 10
    charger_annual_maintenance_pct: float = 0.02   # % of hardware cost
    network_fee_per_charger_year: float = 500.0


@dataclass
class MaintenanceParams:
    # Scheduled + unscheduled per-mile costs
    ev_scheduled_cost_per_mile: float = 0.03
    ev_unscheduled_cost_per_mile: float = 0.02
    ice_scheduled_cost_per_mile: float = 0.07
    ice_unscheduled_cost_per_mile: float = 0.04

    # Tire replacement
    tire_replacement_cost_usd: float = 800.0
    tire_replacement_interval_miles: float = 50000.0

    # Battery replacement (if projected within analysis window)
    battery_replacement_cost_usd: Optional[float] = None
    battery_replacement_year: Optional[int] = None

    # Age escalation (maintenance costs rise as vehicle ages)
    annual_maintenance_escalation_rate: float = 0.02


@dataclass
class InsuranceParams:
    first_year_annual_premium_usd: float = 2400.0
    annual_premium_escalation_rate: float = 0.03
    premium_discount_fleet_pct: float = 0.05    # multi-vehicle fleet discount


@dataclass
class DepreciationParams:
    method: str = "macrs_5"                     # "macrs_5", "macrs_7", "straight_line"
    salvage_value_pct: float = 0.10             # % of net acquisition at end of life
    custom_schedule: Optional[List[float]] = None  # year-by-year retained value %


@dataclass
class TaxIncentiveParams:
    # Federal IRA §30D (commercial clean vehicle credit)
    federal_ev_tax_credit_usd: float = 7500.0
    # §30C EVSE credit: 30% of charging equipment cost, up to $100k
    federal_charger_credit_pct: float = 0.30
    federal_charger_credit_cap_usd: float = 100000.0
    # State / utility
    state_rebate_usd: float = 0.0
    state_charger_rebate_usd: float = 0.0
    utility_rebate_per_vehicle_usd: float = 0.0
    # Depreciation accelerators
    section_179_deduction_pct: float = 1.0      # 100% = full §179 if eligible
    section_179_annual_limit_usd: float = 1160000.0
    bonus_depreciation_pct: float = 0.60        # 60% bonus dep. (2024 schedule)
    # Taxes
    fuel_tax_rate_per_gallon: float = 0.184     # Federal excise tax
    carbon_credit_value_per_tonne: float = 0.0  # optional carbon market value
    corporate_tax_rate: float = 0.21            # for NPV tax-shield calculations
