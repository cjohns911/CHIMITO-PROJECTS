"""CLI entry point for the TCO Electric Fleet model."""

import json
import os
import sys
from pathlib import Path

import click

from ..io.config_loader import load_fleet_config, load_vehicle_types
from ..calculators.tco_engine import TCOEngine
from ..io.csv_exporter import export_yearly_breakdown, export_comparison
from ..io.chart_builder import save_all_charts


def _fmt_usd(value: float) -> str:
    return f"${value:,.2f}"


def _print_summary_table(result, console=None):
    """Print a rich summary table or plain text fallback."""
    try:
        from rich.console import Console
        from rich.table import Table
        from rich.panel import Panel
        from rich import box

        c = console or Console()
        table = Table(box=box.ROUNDED, show_header=True, header_style="bold cyan")
        table.add_column("KPI", style="bold", width=42)
        table.add_column("Value", justify="right", style="green")

        table.add_row("Scenario ID", result.scenario_id)
        table.add_row("Vehicles in Fleet", str(result.vehicle_count))
        table.add_row("Analysis Period", f"{result.analysis_years} years")
        table.add_row("", "")
        table.add_row("Total TCO per Vehicle", _fmt_usd(result.total_tco_per_vehicle))
        table.add_row("Total TCO (Fleet)", _fmt_usd(result.total_tco_fleet))
        table.add_row("NPV TCO per Vehicle", _fmt_usd(result.npv_tco_per_vehicle))
        table.add_row("NPV TCO (Fleet)", _fmt_usd(result.npv_tco_fleet))
        table.add_row("Levelized Cost per Mile", f"${result.levelized_cost_per_mile:.4f}/mi")
        table.add_row("Avg Annual Cost/Vehicle", _fmt_usd(result.average_annual_cost_per_vehicle))
        table.add_row("", "")
        table.add_row("Acquisition Cost", _fmt_usd(result.total_acquisition))
        table.add_row("Total Financing Interest", _fmt_usd(result.total_financing_interest))
        table.add_row("Total Energy Cost", _fmt_usd(result.total_energy))
        table.add_row("Total EVSE Infrastructure", _fmt_usd(result.total_charging_infra))
        table.add_row("Total Maintenance", _fmt_usd(result.total_maintenance))
        table.add_row("Total Insurance", _fmt_usd(result.total_insurance))
        table.add_row("Total Incentives Received", f"-{_fmt_usd(result.total_incentives_received)}")
        table.add_row("", "")
        table.add_row("Lifetime CO2 Emissions", f"{result.total_co2_kg:,.0f} kg")
        if result.break_even_year:
            table.add_row("Break-Even vs Baseline", f"Year {result.break_even_year}")

        c.print(Panel(table, title=f"[bold white]TCO RESULTS — {result.scenario_id}[/]", expand=False))

    except ImportError:
        # Plain text fallback
        print(f"\n{'='*60}")
        print(f"TCO RESULTS — {result.scenario_id}")
        print(f"{'='*60}")
        print(f"  Vehicles:               {result.vehicle_count}")
        print(f"  Analysis Period:        {result.analysis_years} years")
        print(f"  Total TCO/Vehicle:      {_fmt_usd(result.total_tco_per_vehicle)}")
        print(f"  Total TCO Fleet:        {_fmt_usd(result.total_tco_fleet)}")
        print(f"  NPV TCO/Vehicle:        {_fmt_usd(result.npv_tco_per_vehicle)}")
        print(f"  LCPM:                   ${result.levelized_cost_per_mile:.4f}/mi")
        print(f"  Acquisition:            {_fmt_usd(result.total_acquisition)}")
        print(f"  Energy:                 {_fmt_usd(result.total_energy)}")
        print(f"  EVSE Infra:             {_fmt_usd(result.total_charging_infra)}")
        print(f"  Maintenance:            {_fmt_usd(result.total_maintenance)}")
        print(f"  Insurance:              {_fmt_usd(result.total_insurance)}")
        print(f"  Incentives Received:    -{_fmt_usd(result.total_incentives_received)}")
        print(f"  Lifetime CO2:           {result.total_co2_kg:,.0f} kg")
        if result.break_even_year:
            print(f"  Break-Even Year:        {result.break_even_year}")
        print(f"{'='*60}\n")


def _print_comparison_summary(comp, console=None):
    try:
        from rich.console import Console
        from rich.table import Table
        from rich.panel import Panel
        from rich import box

        c = console or Console()
        table = Table(box=box.ROUNDED, header_style="bold magenta")
        table.add_column("Metric", style="bold", width=40)
        table.add_column("EV", justify="right", style="cyan")
        table.add_column("ICE Baseline", justify="right", style="red")
        table.add_column("Delta (EV - ICE)", justify="right", style="yellow")

        def delta_str(d):
            return f"+{_fmt_usd(d)}" if d > 0 else _fmt_usd(d)

        table.add_row(
            "Total TCO/Vehicle",
            _fmt_usd(comp.ev_result.total_tco_per_vehicle),
            _fmt_usd(comp.ice_result.total_tco_per_vehicle),
            delta_str(comp.tco_delta_per_vehicle),
        )
        table.add_row(
            "NPV TCO/Vehicle",
            _fmt_usd(comp.ev_result.npv_tco_per_vehicle),
            _fmt_usd(comp.ice_result.npv_tco_per_vehicle),
            delta_str(comp.npv_delta_per_vehicle),
        )
        table.add_row(
            "Levelized $/mile",
            f"${comp.ev_result.levelized_cost_per_mile:.4f}",
            f"${comp.ice_result.levelized_cost_per_mile:.4f}",
            f"${comp.ev_result.levelized_cost_per_mile - comp.ice_result.levelized_cost_per_mile:+.4f}",
        )
        table.add_row(
            "Total Energy Cost",
            _fmt_usd(comp.ev_result.total_energy),
            _fmt_usd(comp.ice_result.total_energy),
            delta_str(comp.ev_result.total_energy - comp.ice_result.total_energy),
        )
        table.add_row(
            "Total Maintenance",
            _fmt_usd(comp.ev_result.total_maintenance),
            _fmt_usd(comp.ice_result.total_maintenance),
            delta_str(comp.ev_result.total_maintenance - comp.ice_result.total_maintenance),
        )
        table.add_row(
            "Total Incentives",
            _fmt_usd(comp.ev_result.total_incentives_received),
            _fmt_usd(comp.ice_result.total_incentives_received),
            "",
        )
        table.add_row("", "", "", "")
        table.add_row(
            "Lifetime CO2 (kg)",
            f"{comp.ev_result.total_co2_kg:,.0f}",
            f"{comp.ice_result.total_co2_kg:,.0f}",
            f"{comp.lifetime_co2_savings_kg:,.0f} saved",
        )
        table.add_row(
            "Cost per Tonne CO2 Saved",
            "",
            "",
            _fmt_usd(comp.cost_per_tonne_co2_saved) + "/t",
        )
        be = comp.break_even_year
        table.add_row("Break-Even Year", "", "", str(be) if be else "Never in window")

        c.print(Panel(table, title="[bold white]EV vs ICE COMPARISON[/]", expand=False))
    except ImportError:
        ev = comp.ev_result
        ice = comp.ice_result
        print(f"\n{'='*60}")
        print("EV vs ICE COMPARISON")
        print(f"{'='*60}")
        print(f"  EV TCO/Vehicle:  {_fmt_usd(ev.total_tco_per_vehicle)}")
        print(f"  ICE TCO/Vehicle: {_fmt_usd(ice.total_tco_per_vehicle)}")
        print(f"  Delta:           {_fmt_usd(comp.tco_delta_per_vehicle)}")
        print(f"  Break-Even Year: {comp.break_even_year or 'Never'}")
        print(f"  CO2 Savings:     {comp.lifetime_co2_savings_kg:,.0f} kg")
        print(f"{'='*60}\n")


@click.group()
def cli():
    """TCO Electric Fleet — Total Cost of Ownership model for electric vehicle fleets."""
    pass


@cli.command("run")
@click.argument("scenario_file", type=click.Path(exists=True))
@click.option("--years", type=int, default=None, help="Override analysis_years")
@click.option("--vehicles", type=int, default=None, help="Override vehicle_count")
@click.option("--compare", is_flag=True, default=False, help="Run linked ICE baseline comparison")
@click.option("--output-dir", default=None, help="Directory for CSV and chart output")
@click.option("--no-charts", is_flag=True, default=False, help="Skip matplotlib chart generation")
@click.option("--discount-rate", type=float, default=None, help="Discount rate for NPV (e.g. 0.08)")
@click.option("--format", "output_format", type=click.Choice(["table", "json", "csv"]), default="table")
def run_command(scenario_file, years, vehicles, compare, output_dir, no_charts, discount_rate, output_format):
    """Run TCO analysis on a scenario JSON file."""
    config = load_fleet_config(scenario_file)

    effective_discount = discount_rate if discount_rate is not None else config.discount_rate
    effective_output_dir = output_dir or config.output_dir
    os.makedirs(effective_output_dir, exist_ok=True)

    for scenario in config.scenarios:
        # Apply CLI overrides
        if years is not None:
            scenario.analysis_years = years
        if vehicles is not None:
            scenario.vehicle_count = vehicles

        engine = TCOEngine(scenario, discount_rate=effective_discount)

        # Look for comparison scenario
        baseline_engine = None
        if compare and scenario.comparison_scenario_id:
            baseline_scenario = config.get_scenario(scenario.comparison_scenario_id)
            if baseline_scenario:
                if years is not None:
                    baseline_scenario.analysis_years = years
                if vehicles is not None:
                    baseline_scenario.vehicle_count = vehicles
                baseline_engine = TCOEngine(baseline_scenario, discount_rate=effective_discount)

        if baseline_engine:
            comp = engine.compare(baseline_engine)
            result = comp.ev_result

            if output_format == "table":
                _print_comparison_summary(comp)
            elif output_format == "json":
                print(json.dumps({
                    "ev_tco_per_vehicle": result.total_tco_per_vehicle,
                    "ice_tco_per_vehicle": comp.ice_result.total_tco_per_vehicle,
                    "delta": comp.tco_delta_per_vehicle,
                    "break_even_year": comp.break_even_year,
                    "co2_savings_kg": comp.lifetime_co2_savings_kg,
                }, indent=2))

            csv_path = os.path.join(effective_output_dir, f"{scenario.scenario_id}_comparison.csv")
            export_comparison(comp, csv_path)

            if not no_charts:
                save_all_charts(result, effective_output_dir, comparison=comp)
        else:
            result = engine.compute()

            if output_format == "table":
                _print_summary_table(result)
            elif output_format == "json":
                print(json.dumps({
                    "scenario_id": result.scenario_id,
                    "total_tco_per_vehicle": result.total_tco_per_vehicle,
                    "total_tco_fleet": result.total_tco_fleet,
                    "npv_tco_per_vehicle": result.npv_tco_per_vehicle,
                    "levelized_cost_per_mile": result.levelized_cost_per_mile,
                    "break_even_year": result.break_even_year,
                    "total_co2_kg": result.total_co2_kg,
                }, indent=2))

            csv_path = os.path.join(effective_output_dir, f"{scenario.scenario_id}_breakdown.csv")
            export_yearly_breakdown(result, csv_path)

            if not no_charts:
                save_all_charts(result, effective_output_dir)


@cli.command("list-vehicles")
def list_vehicles_command():
    """List all available vehicle specs from the defaults catalog."""
    try:
        specs = load_vehicle_types()
        try:
            from rich.console import Console
            from rich.table import Table
            from rich import box
            c = Console()
            table = Table(box=box.SIMPLE, header_style="bold cyan")
            table.add_column("ID")
            table.add_column("Name")
            table.add_column("Type")
            table.add_column("Drivetrain")
            table.add_column("MSRP")
            table.add_column("Range/MPG")
            for s in specs:
                range_str = f"{s.epa_range_miles} mi" if s.epa_range_miles else f"{s.efficiency_mpg} mpg"
                table.add_row(
                    s.vehicle_id, s.display_name, s.vehicle_type.value,
                    s.drivetrain.value, f"${s.msrp_usd:,.0f}", range_str,
                )
            c.print(table)
        except ImportError:
            for s in specs:
                print(f"{s.vehicle_id:35} {s.display_name:30} {s.drivetrain.value:15} ${s.msrp_usd:,.0f}")
    except FileNotFoundError:
        click.echo("Vehicle types catalog not found. Run from the project root directory.")


@cli.command("validate")
@click.argument("scenario_file", type=click.Path(exists=True))
def validate_command(scenario_file):
    """Validate a scenario JSON file without running the model."""
    try:
        config = load_fleet_config(scenario_file)
        click.echo(f"OK — {len(config.scenarios)} scenario(s) validated in '{config.fleet_name}'")
        for s in config.scenarios:
            click.echo(f"  [{s.scenario_id}] {s.description} — {s.vehicle_count} vehicles, {s.analysis_years} years")
    except Exception as e:
        click.echo(f"Validation ERROR: {e}", err=True)
        sys.exit(1)


@cli.command("sensitivity")
@click.argument("scenario_file", type=click.Path(exists=True))
@click.option("--swing", type=float, default=0.20, help="Swing percentage (default: 0.20 = ±20%)")
@click.option("--output-dir", default="./output", help="Directory for output")
def sensitivity_command(scenario_file, swing, output_dir):
    """Run sensitivity analysis and produce tornado charts for all scenarios."""
    config = load_fleet_config(scenario_file)
    os.makedirs(output_dir, exist_ok=True)
    for scenario in config.scenarios:
        engine = TCOEngine(scenario, discount_rate=config.discount_rate)
        result = engine.compute()
        chart_path = os.path.join(output_dir, f"{scenario.scenario_id}_sensitivity.png")
        from ..io.chart_builder import fleet_sensitivity_tornado
        fleet_sensitivity_tornado(result, chart_path, swing_pct=swing)
        click.echo(f"Sensitivity chart saved: {chart_path}")


if __name__ == "__main__":
    cli()
