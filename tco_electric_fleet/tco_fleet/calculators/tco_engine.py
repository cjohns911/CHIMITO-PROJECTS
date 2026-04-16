"""TCO Engine: orchestrates all calculators to produce a TCOResult."""

from typing import Optional

from ..models.fleet import FleetScenario
from ..models.results import YearlyCostLine, TCOResult, ComparisonResult
from ..utils.financial import npv
from .acquisition import AcquisitionCalculator
from .financing import FinancingCalculator
from .energy import EnergyCalculator
from .charging import ChargingCalculator
from .maintenance import MaintenanceCalculator
from .insurance import InsuranceCalculator
from .depreciation import DepreciationCalculator
from .taxes_incentives import TaxIncentivesCalculator


class TCOEngine:
    """Compute total cost of ownership for a FleetScenario."""

    def __init__(self, scenario: FleetScenario, discount_rate: float = 0.08):
        self.scenario = scenario
        self.discount_rate = discount_rate

        # --- Initialise sub-calculators ---
        s = scenario
        v = s.vehicle_spec

        self.acq_calc = AcquisitionCalculator(s.acquisition, v, s.tax_incentives, s.financing)
        net_cost = self.acq_calc.net_acquisition_cost

        self.fin_calc = FinancingCalculator(s.financing, net_cost)

        self.energy_calc = EnergyCalculator(s.energy, v)

        self.charging_calc = ChargingCalculator(
            s.charging_infra, v, s.tax_incentives, s.vehicle_count
        )

        self.maint_calc = MaintenanceCalculator(s.maintenance, v, s.energy.annual_miles)

        self.ins_calc = InsuranceCalculator(s.insurance)

        self.dep_calc = DepreciationCalculator(
            s.depreciation, net_cost, s.analysis_years, s.tax_incentives
        )

        self.tax_calc = TaxIncentivesCalculator(
            s.tax_incentives,
            v,
            net_cost,
            self.charging_calc.gross_evse_capex,
            s.energy.annual_miles,
        )

    # ------------------------------------------------------------------
    # Core computation
    # ------------------------------------------------------------------
    def compute(self, baseline_result: Optional[TCOResult] = None) -> TCOResult:
        s = self.scenario
        yearly: list[YearlyCostLine] = []
        cumulative_per_vehicle = 0.0
        cumulative_fleet = 0.0
        cumulative_delta = 0.0

        per_vehicle_cashflows = []

        for year in range(1, s.analysis_years + 1):
            # --- Energy ---
            energy = self.energy_calc.year_cost(year)

            # --- CO2 savings vs baseline (for carbon credits) ---
            baseline_co2 = 0.0
            if baseline_result and len(baseline_result.yearly_breakdown) >= year:
                baseline_co2 = baseline_result.yearly_breakdown[year - 1].co2_emissions_kg
            co2_savings = max(0.0, baseline_co2 - energy["co2_kg"])

            # --- Other cost components ---
            charging = self.charging_calc.year_cost(year)
            maint = self.maint_calc.year_cost(year)
            ins = self.ins_calc.year_cost(year)
            dep = self.dep_calc.year_cost(year)
            tax = self.tax_calc.year_cost(year, co2_savings)
            fin = self.fin_calc.year_summary(year)

            # --- Acquisition (year 1 down payment or full cash) ---
            acq_yr1 = self.acq_calc.year_cost(year)

            # --- Per-vehicle total cash outflow ---
            # Outflows: down payment (yr1), loan payments, energy, EVSE opex (amortized capex is
            # non-cash but included for TCO), maintenance, insurance
            # Inflows (negatives): incentives received, tax shields
            per_vehicle = (
                acq_yr1                          # down payment or full cash in yr1
                + fin["payment"]                 # annual loan/lease payments
                + energy["total"]
                + charging["capex"]              # amortized
                + charging["opex"]
                + maint["total"]
                + ins
                - tax["total"]                   # incentives reduce cost
                - dep["tax_shield"]              # depreciation tax shield
            )

            cumulative_per_vehicle += per_vehicle
            fleet_total = per_vehicle * s.vehicle_count
            cumulative_fleet += fleet_total

            # --- Delta vs baseline ---
            delta: Optional[float] = None
            cum_delta: Optional[float] = None
            if baseline_result and len(baseline_result.yearly_breakdown) >= year:
                baseline_line = baseline_result.yearly_breakdown[year - 1]
                delta = per_vehicle - baseline_line.per_vehicle_total
                cumulative_delta += delta
                cum_delta = cumulative_delta

            per_vehicle_cashflows.append(per_vehicle)

            co2_savings_line: Optional[float] = co2_savings if baseline_result else None

            line = YearlyCostLine(
                year=year,
                vehicle_net_price=self.acq_calc.net_acquisition_cost if year == 1 else 0.0,
                down_payment=acq_yr1,
                loan_payment=fin["payment"],
                interest_paid=fin["interest"],
                principal_paid=fin["principal"],
                outstanding_balance=fin["balance"],
                energy_depot_cost=energy["depot"],
                energy_demand_charge=energy["demand"],
                energy_public_cost=energy["public"],
                energy_total=energy["total"],
                charging_infra_capex=charging["capex"],
                charging_infra_opex=charging["opex"],
                charging_infra_total=charging["total"],
                maintenance_scheduled=maint["scheduled"],
                maintenance_unscheduled=maint["unscheduled"],
                maintenance_tires=maint["tires"],
                maintenance_battery=maint["battery"],
                maintenance_total=maint["total"],
                insurance_cost=ins,
                depreciation_book=dep["book_depreciation"],
                depreciation_tax=dep["tax_depreciation"],
                tax_depreciation_shield=dep["tax_shield"],
                residual_book_value=dep["residual_book_value"],
                tax_incentives_applied=tax["total"],
                per_vehicle_total=per_vehicle,
                cumulative_per_vehicle=cumulative_per_vehicle,
                fleet_total_cost=fleet_total,
                cumulative_fleet_cost=cumulative_fleet,
                delta_vs_baseline=delta,
                cumulative_delta_vs_baseline=cum_delta,
                co2_emissions_kg=energy["co2_kg"],
                co2_savings_vs_baseline_kg=co2_savings_line,
            )
            yearly.append(line)

        # --- Summary KPIs ---
        total_per_vehicle = sum(l.per_vehicle_total for l in yearly)
        total_fleet = total_per_vehicle * s.vehicle_count
        npv_per_vehicle = npv(per_vehicle_cashflows, self.discount_rate)
        npv_fleet = npv_per_vehicle * s.vehicle_count
        total_miles = s.analysis_years * s.energy.annual_miles
        lcpm = total_per_vehicle / total_miles if total_miles else 0.0
        avg_annual = total_per_vehicle / s.analysis_years

        # Break-even year (first year cumulative delta flips negative = EV cheaper)
        break_even = None
        if baseline_result:
            for line in yearly:
                if line.cumulative_delta_vs_baseline is not None and line.cumulative_delta_vs_baseline <= 0:
                    break_even = line.year
                    break

        total_co2 = sum(l.co2_emissions_kg for l in yearly)
        total_co2_savings = (
            sum(l.co2_savings_vs_baseline_kg for l in yearly if l.co2_savings_vs_baseline_kg is not None)
            if baseline_result else None
        )

        return TCOResult(
            scenario_id=s.scenario_id,
            vehicle_count=s.vehicle_count,
            analysis_years=s.analysis_years,
            yearly_breakdown=yearly,
            total_tco_per_vehicle=total_per_vehicle,
            total_tco_fleet=total_fleet,
            npv_tco_per_vehicle=npv_per_vehicle,
            npv_tco_fleet=npv_fleet,
            levelized_cost_per_mile=lcpm,
            average_annual_cost_per_vehicle=avg_annual,
            break_even_year=break_even,
            total_acquisition=self.acq_calc.net_acquisition_cost,
            total_financing_interest=sum(l.interest_paid for l in yearly),
            total_energy=sum(l.energy_total for l in yearly),
            total_charging_infra=sum(l.charging_infra_total for l in yearly),
            total_maintenance=sum(l.maintenance_total for l in yearly),
            total_insurance=sum(l.insurance_cost for l in yearly),
            total_incentives_received=sum(l.tax_incentives_applied for l in yearly),
            total_co2_kg=total_co2,
            total_co2_savings_vs_baseline_kg=total_co2_savings,
        )

    def compare(self, baseline_engine: "TCOEngine") -> ComparisonResult:
        """Run both scenarios and produce a ComparisonResult."""
        ice_result = baseline_engine.compute()
        ev_result = self.compute(baseline_result=ice_result)

        delta_pv = ev_result.total_tco_per_vehicle - ice_result.total_tco_per_vehicle
        delta_fleet = delta_pv * self.scenario.vehicle_count
        npv_delta = ev_result.npv_tco_per_vehicle - ice_result.npv_tco_per_vehicle

        total_co2_savings = ev_result.total_co2_savings_vs_baseline_kg or 0.0
        if total_co2_savings > 0:
            cost_per_tonne = (delta_pv / (total_co2_savings / 1000.0))
        else:
            cost_per_tonne = 0.0

        return ComparisonResult(
            ev_result=ev_result,
            ice_result=ice_result,
            tco_delta_per_vehicle=delta_pv,
            tco_delta_fleet=delta_fleet,
            npv_delta_per_vehicle=npv_delta,
            break_even_year=ev_result.break_even_year,
            lifetime_co2_savings_kg=total_co2_savings,
            cost_per_tonne_co2_saved=cost_per_tonne,
        )
