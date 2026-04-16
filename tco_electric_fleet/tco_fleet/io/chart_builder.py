"""Chart builder: matplotlib visualizations for TCO results."""

import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ..models.results import TCOResult, ComparisonResult


def _ensure_dir(path: str):
    Path(path).parent.mkdir(parents=True, exist_ok=True)


def stacked_annual_cost_bar(result: TCOResult, output_path: Optional[str] = None):
    """Stacked bar chart: annual per-vehicle costs by category."""
    try:
        import matplotlib.pyplot as plt
        import matplotlib.ticker as mticker
        import numpy as np
    except ImportError:
        print("matplotlib not available; skipping chart")
        return None

    years = [l.year for l in result.yearly_breakdown]
    categories = {
        "Energy": [l.energy_total for l in result.yearly_breakdown],
        "Maintenance": [l.maintenance_total for l in result.yearly_breakdown],
        "Insurance": [l.insurance_cost for l in result.yearly_breakdown],
        "Financing": [l.loan_payment for l in result.yearly_breakdown],
        "EVSE": [l.charging_infra_total for l in result.yearly_breakdown],
        "Incentives (-)": [-l.tax_incentives_applied for l in result.yearly_breakdown],
    }

    colors = ["#2196F3", "#FF9800", "#9C27B0", "#4CAF50", "#00BCD4", "#F44336"]
    fig, ax = plt.subplots(figsize=(12, 6))

    bottoms = [0.0] * len(years)
    for (label, values), color in zip(categories.items(), colors):
        ax.bar(years, values, bottom=bottoms, label=label, color=color, alpha=0.85)
        bottoms = [b + v for b, v in zip(bottoms, values)]

    ax.set_xlabel("Year", fontsize=11)
    ax.set_ylabel("Cost per Vehicle (USD)", fontsize=11)
    ax.set_title(f"Annual TCO Breakdown — {result.scenario_id}", fontsize=13, fontweight="bold")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.legend(loc="upper right", fontsize=9)
    ax.set_xticks(years)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()

    if output_path:
        _ensure_dir(output_path)
        fig.savefig(output_path, dpi=150, bbox_inches="tight")
        print(f"Saved chart -> {output_path}")
    return fig


def cumulative_tco_line(
    ev_result: TCOResult,
    ice_result: Optional[TCOResult] = None,
    output_path: Optional[str] = None,
):
    """Line chart: cumulative per-vehicle TCO over time, with optional EV vs ICE comparison."""
    try:
        import matplotlib.pyplot as plt
        import matplotlib.ticker as mticker
    except ImportError:
        print("matplotlib not available; skipping chart")
        return None

    years = [l.year for l in ev_result.yearly_breakdown]
    ev_cumulative = [l.cumulative_per_vehicle for l in ev_result.yearly_breakdown]

    fig, ax = plt.subplots(figsize=(11, 6))
    ax.plot(years, ev_cumulative, color="#2196F3", linewidth=2.5, marker="o", label="EV Fleet")

    if ice_result:
        ice_cumulative = [l.cumulative_per_vehicle for l in ice_result.yearly_breakdown]
        ax.plot(years, ice_cumulative, color="#FF5722", linewidth=2.5, marker="s",
                linestyle="--", label="ICE Fleet")

        # Annotate break-even
        for i, (ev_val, ice_val) in enumerate(zip(ev_cumulative, ice_cumulative)):
            if ev_val <= ice_val:
                ax.axvline(x=years[i], color="green", linestyle=":", linewidth=1.5)
                ax.annotate(
                    f"Break-even\nYear {years[i]}",
                    xy=(years[i], ev_val),
                    xytext=(years[i] + 0.3, ev_val * 0.9),
                    fontsize=9, color="green",
                    arrowprops=dict(arrowstyle="->", color="green"),
                )
                break

    ax.set_xlabel("Year", fontsize=11)
    ax.set_ylabel("Cumulative Cost per Vehicle (USD)", fontsize=11)
    ax.set_title("Cumulative TCO Over Time", fontsize=13, fontweight="bold")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.legend(fontsize=10)
    ax.grid(linestyle="--", alpha=0.4)
    ax.set_xticks(years)
    fig.tight_layout()

    if output_path:
        _ensure_dir(output_path)
        fig.savefig(output_path, dpi=150, bbox_inches="tight")
        print(f"Saved chart -> {output_path}")
    return fig


def cost_category_pie(result: TCOResult, output_path: Optional[str] = None):
    """Pie chart: lifetime cost breakdown by category per vehicle."""
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not available; skipping chart")
        return None

    categories = {
        "Acquisition": result.total_acquisition,
        "Financing Interest": result.total_financing_interest,
        "Energy": result.total_energy,
        "EVSE Infra": result.total_charging_infra,
        "Maintenance": result.total_maintenance,
        "Insurance": result.total_insurance,
    }
    incentives = result.total_incentives_received
    if incentives > 0:
        categories["Incentives (-)"] = -incentives

    labels = [k for k, v in categories.items() if v > 0]
    sizes = [v for v in categories.values() if v > 0]
    colors = ["#2196F3", "#4CAF50", "#FF9800", "#00BCD4", "#9C27B0", "#607D8B", "#F44336"]

    fig, ax = plt.subplots(figsize=(9, 7))
    wedges, texts, autotexts = ax.pie(
        sizes,
        labels=labels,
        autopct="%1.1f%%",
        colors=colors[: len(labels)],
        startangle=140,
        pctdistance=0.82,
    )
    for text in autotexts:
        text.set_fontsize(9)
    ax.set_title(
        f"Lifetime Cost Category Breakdown\n{result.scenario_id} (per vehicle)",
        fontsize=12, fontweight="bold",
    )
    fig.tight_layout()

    if output_path:
        _ensure_dir(output_path)
        fig.savefig(output_path, dpi=150, bbox_inches="tight")
        print(f"Saved chart -> {output_path}")
    return fig


def fleet_sensitivity_tornado(
    result: TCOResult,
    output_path: Optional[str] = None,
    swing_pct: float = 0.20,
):
    """Tornado chart: NPV sensitivity to ±swing_pct changes in key inputs.

    Uses the yearly_breakdown data to estimate sensitivity by scaling
    the dominant cost lines up and down.
    """
    try:
        import matplotlib.pyplot as plt
        import matplotlib.ticker as mticker
    except ImportError:
        print("matplotlib not available; skipping chart")
        return None

    base_npv = result.npv_tco_per_vehicle

    # Approximate sensitivities by scaling each cost category
    categories = {
        "Electricity Price": sum(l.energy_depot_cost + l.energy_public_cost for l in result.yearly_breakdown),
        "Annual Miles": sum(l.energy_total + l.maintenance_total for l in result.yearly_breakdown),
        "Maintenance Cost": result.total_maintenance,
        "Insurance Cost": result.total_insurance,
        "Financing Rate": result.total_financing_interest,
        "Incentives": -result.total_incentives_received,
        "Vehicle Price": result.total_acquisition,
    }

    sensitivities: List[Tuple[str, float, float]] = []
    for label, cost_impact in categories.items():
        high = base_npv + cost_impact * swing_pct
        low = base_npv - cost_impact * swing_pct
        sensitivities.append((label, low, high))

    # Sort by range width (widest = most sensitive)
    sensitivities.sort(key=lambda x: x[2] - x[1], reverse=True)

    fig, ax = plt.subplots(figsize=(10, 6))
    y_positions = range(len(sensitivities))

    for i, (label, low, high) in enumerate(sensitivities):
        ax.barh(i, high - base_npv, left=base_npv, color="#2196F3", alpha=0.8, height=0.5)
        ax.barh(i, low - base_npv, left=base_npv, color="#FF5722", alpha=0.8, height=0.5)

    ax.axvline(x=base_npv, color="black", linewidth=1.5, linestyle="-")
    ax.set_yticks(list(y_positions))
    ax.set_yticklabels([s[0] for s in sensitivities], fontsize=10)
    ax.set_xlabel("NPV TCO per Vehicle (USD)", fontsize=11)
    ax.set_title(f"Sensitivity Tornado — ±{int(swing_pct*100)}% swing", fontsize=13, fontweight="bold")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.grid(axis="x", linestyle="--", alpha=0.4)

    # Legend
    import matplotlib.patches as mpatches
    ax.legend(
        handles=[
            mpatches.Patch(color="#FF5722", alpha=0.8, label=f"-{int(swing_pct*100)}%"),
            mpatches.Patch(color="#2196F3", alpha=0.8, label=f"+{int(swing_pct*100)}%"),
        ],
        fontsize=9,
    )
    fig.tight_layout()

    if output_path:
        _ensure_dir(output_path)
        fig.savefig(output_path, dpi=150, bbox_inches="tight")
        print(f"Saved chart -> {output_path}")
    return fig


def save_all_charts(result: TCOResult, output_dir: str, comparison: Optional[ComparisonResult] = None):
    """Save all four chart types to output_dir."""
    sid = result.scenario_id
    stacked_annual_cost_bar(result, os.path.join(output_dir, f"{sid}_annual_costs.png"))
    cost_category_pie(result, os.path.join(output_dir, f"{sid}_cost_pie.png"))
    fleet_sensitivity_tornado(result, os.path.join(output_dir, f"{sid}_sensitivity.png"))
    if comparison:
        cumulative_tco_line(
            comparison.ev_result,
            comparison.ice_result,
            os.path.join(output_dir, f"{sid}_cumulative_comparison.png"),
        )
    else:
        cumulative_tco_line(result, output_path=os.path.join(output_dir, f"{sid}_cumulative.png"))
