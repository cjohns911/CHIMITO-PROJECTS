"""CSV export for TCO results."""

import os
from pathlib import Path

from ..models.results import TCOResult, ComparisonResult


def _ensure_dir(path: str):
    Path(path).parent.mkdir(parents=True, exist_ok=True)


def export_yearly_breakdown(result: TCOResult, output_path: str) -> None:
    """Write year-by-year cost breakdown to CSV."""
    try:
        import pandas as pd
    except ImportError:
        _export_yearly_csv_manual(result, output_path)
        return

    rows = []
    for line in result.yearly_breakdown:
        rows.append({
            "Year": line.year,
            "Net Vehicle Price ($)": line.vehicle_net_price,
            "Down Payment ($)": line.down_payment,
            "Loan Payment ($)": line.loan_payment,
            "Interest Paid ($)": line.interest_paid,
            "Principal Paid ($)": line.principal_paid,
            "Outstanding Balance ($)": line.outstanding_balance,
            "Energy - Depot ($)": line.energy_depot_cost,
            "Energy - Demand Charge ($)": line.energy_demand_charge,
            "Energy - Public Charging ($)": line.energy_public_cost,
            "Energy Total ($)": line.energy_total,
            "EVSE CapEx - Amortized ($)": line.charging_infra_capex,
            "EVSE OpEx ($)": line.charging_infra_opex,
            "EVSE Total ($)": line.charging_infra_total,
            "Maintenance - Scheduled ($)": line.maintenance_scheduled,
            "Maintenance - Unscheduled ($)": line.maintenance_unscheduled,
            "Maintenance - Tires ($)": line.maintenance_tires,
            "Maintenance - Battery ($)": line.maintenance_battery,
            "Maintenance Total ($)": line.maintenance_total,
            "Insurance ($)": line.insurance_cost,
            "Book Depreciation ($)": line.depreciation_book,
            "Tax Depreciation ($)": line.depreciation_tax,
            "Tax Depreciation Shield ($)": line.tax_depreciation_shield,
            "Residual Book Value ($)": line.residual_book_value,
            "Incentives Applied ($)": line.tax_incentives_applied,
            "Per-Vehicle Total ($)": line.per_vehicle_total,
            "Cumulative Per-Vehicle ($)": line.cumulative_per_vehicle,
            "Fleet Total ($)": line.fleet_total_cost,
            "Cumulative Fleet ($)": line.cumulative_fleet_cost,
            "Delta vs Baseline ($)": line.delta_vs_baseline,
            "Cumulative Delta vs Baseline ($)": line.cumulative_delta_vs_baseline,
            "CO2 Emissions (kg)": line.co2_emissions_kg,
            "CO2 Savings vs Baseline (kg)": line.co2_savings_vs_baseline_kg,
        })

    df = pd.DataFrame(rows)

    # Append summary KPIs at the bottom
    summary_rows = [
        {},
        {"Year": "--- SUMMARY KPIS ---"},
        {"Year": "Total TCO per Vehicle ($)", "Per-Vehicle Total ($)": result.total_tco_per_vehicle},
        {"Year": "Total TCO Fleet ($)", "Fleet Total ($)": result.total_tco_fleet},
        {"Year": "NPV TCO per Vehicle ($)", "Per-Vehicle Total ($)": result.npv_tco_per_vehicle},
        {"Year": "Levelized Cost per Mile ($/mi)", "Per-Vehicle Total ($)": result.levelized_cost_per_mile},
        {"Year": "Avg Annual Cost/Vehicle ($)", "Per-Vehicle Total ($)": result.average_annual_cost_per_vehicle},
        {"Year": "Break-Even Year vs Baseline", "Per-Vehicle Total ($)": result.break_even_year},
        {"Year": "Total CO2 (kg)", "CO2 Emissions (kg)": result.total_co2_kg},
    ]
    df_summary = pd.DataFrame(summary_rows)
    df_full = pd.concat([df, df_summary], ignore_index=True)

    _ensure_dir(output_path)
    df_full.to_csv(output_path, index=False, float_format="%.2f")
    print(f"Exported yearly breakdown -> {output_path}")


def export_comparison(comparison: ComparisonResult, output_path: str) -> None:
    """Write side-by-side EV vs ICE comparison to CSV."""
    try:
        import pandas as pd
    except ImportError:
        print("pandas not available; skipping comparison export")
        return

    ev = comparison.ev_result
    ice = comparison.ice_result

    rows = []
    for year in range(1, ev.analysis_years + 1):
        ev_line = ev.yearly_breakdown[year - 1] if year <= len(ev.yearly_breakdown) else None
        ice_line = ice.yearly_breakdown[year - 1] if year <= len(ice.yearly_breakdown) else None

        rows.append({
            "Year": year,
            "EV - Energy ($)": ev_line.energy_total if ev_line else None,
            "EV - EVSE ($)": ev_line.charging_infra_total if ev_line else None,
            "EV - Maintenance ($)": ev_line.maintenance_total if ev_line else None,
            "EV - Insurance ($)": ev_line.insurance_cost if ev_line else None,
            "EV - Financing ($)": ev_line.loan_payment if ev_line else None,
            "EV - Incentives ($)": ev_line.tax_incentives_applied if ev_line else None,
            "EV - Per-Vehicle Total ($)": ev_line.per_vehicle_total if ev_line else None,
            "EV - Cumulative ($)": ev_line.cumulative_per_vehicle if ev_line else None,
            "ICE - Energy ($)": ice_line.energy_total if ice_line else None,
            "ICE - Maintenance ($)": ice_line.maintenance_total if ice_line else None,
            "ICE - Insurance ($)": ice_line.insurance_cost if ice_line else None,
            "ICE - Financing ($)": ice_line.loan_payment if ice_line else None,
            "ICE - Per-Vehicle Total ($)": ice_line.per_vehicle_total if ice_line else None,
            "ICE - Cumulative ($)": ice_line.cumulative_per_vehicle if ice_line else None,
            "Annual Delta EV-ICE ($)": ev_line.delta_vs_baseline if ev_line else None,
            "Cumulative Delta ($)": ev_line.cumulative_delta_vs_baseline if ev_line else None,
            "EV CO2 (kg)": ev_line.co2_emissions_kg if ev_line else None,
            "ICE CO2 (kg)": ice_line.co2_emissions_kg if ice_line else None,
            "CO2 Savings (kg)": ev_line.co2_savings_vs_baseline_kg if ev_line else None,
        })

    df = pd.DataFrame(rows)

    summary = [
        {},
        {"Year": "--- COMPARISON SUMMARY ---"},
        {"Year": "Lifetime TCO Delta per Vehicle (EV - ICE)", "Annual Delta EV-ICE ($)": comparison.tco_delta_per_vehicle},
        {"Year": "Lifetime TCO Delta Fleet", "Annual Delta EV-ICE ($)": comparison.tco_delta_fleet},
        {"Year": "NPV Delta per Vehicle", "Annual Delta EV-ICE ($)": comparison.npv_delta_per_vehicle},
        {"Year": "Break-Even Year", "Annual Delta EV-ICE ($)": comparison.break_even_year},
        {"Year": "Lifetime CO2 Savings (kg)", "CO2 Savings (kg)": comparison.lifetime_co2_savings_kg},
        {"Year": "Cost per Tonne CO2 Saved ($/tonne)", "Annual Delta EV-ICE ($)": comparison.cost_per_tonne_co2_saved},
    ]
    df_summary = pd.DataFrame(summary)
    df_full = pd.concat([df, df_summary], ignore_index=True)

    _ensure_dir(output_path)
    df_full.to_csv(output_path, index=False, float_format="%.2f")
    print(f"Exported comparison -> {output_path}")


def _export_yearly_csv_manual(result: TCOResult, output_path: str) -> None:
    """Fallback CSV writer without pandas."""
    _ensure_dir(output_path)
    with open(output_path, "w") as f:
        f.write("Year,Per-Vehicle Total ($),Fleet Total ($),Energy ($),Maintenance ($),Insurance ($),CO2 (kg)\n")
        for line in result.yearly_breakdown:
            f.write(
                f"{line.year},{line.per_vehicle_total:.2f},{line.fleet_total_cost:.2f},"
                f"{line.energy_total:.2f},{line.maintenance_total:.2f},"
                f"{line.insurance_cost:.2f},{line.co2_emissions_kg:.1f}\n"
            )
    print(f"Exported (basic) -> {output_path}")
