"""Result dataclasses for TCO calculations."""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class YearlyCostLine:
    year: int

    # --- Acquisition & Financing (per vehicle) ---
    vehicle_net_price: float = 0.0          # acquisition cost net of incentives
    down_payment: float = 0.0
    loan_payment: float = 0.0
    interest_paid: float = 0.0
    principal_paid: float = 0.0
    outstanding_balance: float = 0.0

    # --- Energy (per vehicle) ---
    energy_depot_cost: float = 0.0
    energy_demand_charge: float = 0.0
    energy_public_cost: float = 0.0
    energy_total: float = 0.0

    # --- Charging Infrastructure (per vehicle share) ---
    charging_infra_capex: float = 0.0       # amortized EVSE capex
    charging_infra_opex: float = 0.0        # maintenance + network fees
    charging_infra_total: float = 0.0

    # --- Maintenance (per vehicle) ---
    maintenance_scheduled: float = 0.0
    maintenance_unscheduled: float = 0.0
    maintenance_tires: float = 0.0
    maintenance_battery: float = 0.0
    maintenance_total: float = 0.0

    # --- Insurance (per vehicle) ---
    insurance_cost: float = 0.0

    # --- Depreciation (per vehicle) ---
    depreciation_book: float = 0.0
    depreciation_tax: float = 0.0
    tax_depreciation_shield: float = 0.0    # tax_dep * corporate_tax_rate
    residual_book_value: float = 0.0

    # --- Incentives (per vehicle) ---
    tax_incentives_applied: float = 0.0     # net credits / rebates this year

    # --- Per-vehicle subtotal ---
    per_vehicle_total: float = 0.0
    cumulative_per_vehicle: float = 0.0

    # --- Fleet totals ---
    fleet_total_cost: float = 0.0
    cumulative_fleet_cost: float = 0.0

    # --- Comparison deltas (populated when comparison scenario is available) ---
    delta_vs_baseline: Optional[float] = None
    cumulative_delta_vs_baseline: Optional[float] = None

    # --- ESG ---
    co2_emissions_kg: float = 0.0
    co2_savings_vs_baseline_kg: Optional[float] = None


@dataclass
class TCOResult:
    scenario_id: str
    vehicle_count: int
    analysis_years: int
    yearly_breakdown: List[YearlyCostLine] = field(default_factory=list)

    # --- Summary KPIs ---
    total_tco_per_vehicle: float = 0.0
    total_tco_fleet: float = 0.0
    npv_tco_per_vehicle: float = 0.0
    npv_tco_fleet: float = 0.0
    levelized_cost_per_mile: float = 0.0
    average_annual_cost_per_vehicle: float = 0.0
    break_even_year: Optional[int] = None       # vs. baseline; None if never

    # --- Lifetime cost category totals (per vehicle) ---
    total_acquisition: float = 0.0
    total_financing_interest: float = 0.0
    total_energy: float = 0.0
    total_charging_infra: float = 0.0
    total_maintenance: float = 0.0
    total_insurance: float = 0.0
    total_incentives_received: float = 0.0

    # --- ESG ---
    total_co2_kg: float = 0.0
    total_co2_savings_vs_baseline_kg: Optional[float] = None


@dataclass
class ComparisonResult:
    ev_result: TCOResult
    ice_result: TCOResult

    # --- Delta KPIs ---
    tco_delta_per_vehicle: float = 0.0          # positive = EV costs more lifetime
    tco_delta_fleet: float = 0.0
    npv_delta_per_vehicle: float = 0.0
    break_even_year: Optional[int] = None       # first year cumulative EV cost ≤ ICE

    # --- ESG ---
    lifetime_co2_savings_kg: float = 0.0
    cost_per_tonne_co2_saved: float = 0.0       # negative = EV saves money AND carbon
