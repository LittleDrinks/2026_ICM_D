#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""analyze_knicks_acquisition_plots.py

Generate charts to assess the rationality of Knicks 2026-27 acquisition strategies:
- Commercial value: star revenue, gate/merch modulation via wins/saturation, total revenue.
- Team strength: TS_raw/TS_adj, projected wins, competitiveness S_sat.
- Risk/finance: expected profit and CVaR from the RH-SMIP engine outputs.

All plot text is English.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from run_engine import USER_CONFIG, convert_config_to_params, create_initial_state
from src.core.types import Decision
from src.engine.engine import NYKADMSEngine, EngineConfig
from src.models.finance import (
    compute_total_revenue,
    compute_total_cost,
    compute_star_revenue,
    compute_gate_revenue,
    compute_merch_revenue,
)
from src.models.performance import (
    compute_ts_raw,
    compute_chemistry,
    compute_injury_dro,
    compute_staff_effect,
    compute_ts_adj,
    wins_from_strength,
    compute_competitiveness,
    compute_saturation,
)

# Reuse trade + draft construction from the simulation script
import simulate_knicks_acquisition_strategy as sim


# ----------------------------
# Plot style (SCI publication: elegant, muted palette)
# ----------------------------
plt.style.use("seaborn-v0_8-whitegrid")
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif", "CMU Serif"],
    "mathtext.fontset": "cm",
    "font.size": 11,
    "axes.labelsize": 12,
    "axes.titlesize": 13,
    "axes.titleweight": "normal",
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 9,
    "legend.frameon": True,
    "legend.framealpha": 0.9,
    "legend.edgecolor": "0.85",
    "figure.dpi": 150,
    "savefig.dpi": 600,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.05,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.8,
    "grid.alpha": 0.35,
    "grid.linewidth": 0.5,
    "lines.linewidth": 1.8,
    "lines.markersize": 7,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
})

# Muted, elegant SCI palette (pastel-inspired)
COLORS = {
    "baseline": "#607D8B",   # blue-grey
    "t1": "#81B3D2",         # soft sky blue
    "t2": "#D4A5A5",         # dusty rose
    "t3": "#A8D5BA",         # sage green
    "accent": "#E8C07D",     # muted gold
    "danger": "#C97C7C",     # muted coral
    "light": "#B0BEC5",      # light grey
    "dark": "#455A64",       # dark grey for text/lines
}


def _ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def compute_team_metrics(cfg, state) -> Dict[str, float]:
    # Performance chain (mirrors run_engine.py Step 1)
    ts_raw = compute_ts_raw(state.roster)
    chem = compute_chemistry(state.chemistry, gamma_1=cfg.gamma_1, gamma_2=cfg.gamma_2)

    # Deterministic injury proxy (we are comparing scenarios, not forecasting injuries here)
    injury_rates = {pid: 0.05 for pid in state.roster.keys()}
    injury_dro = compute_injury_dro(state.roster, injury_rates, kappa=cfg.kappa)

    staff = compute_staff_effect(
        coach_score=cfg.coach_score,
        win_rate_recent=state.chemistry.win_rate_recent,
    )

    ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
    wins = wins_from_strength(ts_adj, a0=cfg.a0, a1=cfg.a1)
    s_sat = compute_competitiveness(wins, K=cfg.K, r=cfg.r, W_0=cfg.W0)

    # Roster quality proxies
    pps_vals = np.array([p.pps for p in state.roster.values()], dtype=float)
    brand_vals = np.array([
        (p.brand if p.brand is not None else (p.pps * 0.7 + p.experience * 3.0))
        for p in state.roster.values()
    ], dtype=float)

    return {
        "ts_raw": float(ts_raw),
        "ts_adj": float(ts_adj),
        "wins": float(wins),
        "s_sat": float(s_sat),
        "avg_pps": float(np.mean(pps_vals)) if len(pps_vals) else 0.0,
        "avg_brand": float(np.mean(brand_vals)) if len(brand_vals) else 0.0,
        "total_salary": float(state.total_salary),
        "roster_size": float(state.roster_size),
    }


def compute_commercial_metrics(state, wins: float) -> Dict[str, float]:
    decision = Decision()  # neutral business levers

    # Saturation used internally; we compute it for decomposition
    s_sat = compute_saturation(wins)

    gate = compute_gate_revenue(
        ticketing=decision.ticketing,
        market_saturation=s_sat,
        fan_satisfaction=state.market.fan_satisfaction,
        wins=wins,
    )
    merch = compute_merch_revenue(
        merch=decision.merch,
        market_saturation=s_sat,
        brand_value=state.market.brand_value,
    )
    tv_monthly = state.market.tv_revenue / 12
    star = compute_star_revenue(state.roster)

    total_rev = compute_total_revenue(state, decision, wins, include_extensions=False)
    total_cost = compute_total_cost(state, decision)
    profit = total_rev - total_cost

    # Revenue decomposition (note: compute_total_revenue modulates TV+Gate+Merch by s_sat)
    base = tv_monthly + gate + merch
    modulated = s_sat * base

    return {
        "s_sat_internal": float(s_sat),
        "tv_m": float(tv_monthly),
        "gate_m": float(gate),
        "merch_m": float(merch),
        "star_m": float(star),
        "base_m": float(base),
        "modulated_m": float(modulated),
        "total_revenue_m": float(total_rev),
        "total_cost_m": float(total_cost),
        "profit_m": float(profit),
    }


def build_states_from_sim(cfg, scnext_csv: Path) -> Tuple[Dict[str, object], object]:
    baseline_state = create_initial_state(cfg)
    sim.enrich_state_from_roster_csv(baseline_state, Path("data") / "nyk_roster_2026.csv")

    df_sc = sim.load_scnext300_csv(scnext_csv)
    rookie_pick = sim.select_pick_21_prospect(df_sc, preferred_positions=["SF", "SG", "PF", "C", "PG"])
    rookie_pps = sim.grade_to_rookie_pps(rookie_pick.grade)
    rookie = sim.IncomingPlayerSpec(
        player_id=f"R21_{''.join([c if c.isalnum() else '_' for c in rookie_pick.name])[:20]}",
        name=f"{rookie_pick.name} (Rookie #21)",
        position=sim.pos_to_position_enum(rookie_pick.pos),
        age=19,
        pps=rookie_pps,
        durability=85.0,
        salary_m=3.0,
        remaining_years=4,
        brand=40.0,
    )

    proposals: List[sim.TradeProposal] = sim.get_default_trade_proposals()

    states = {"Baseline": baseline_state}
    for pr in proposals:
        outgoing_ids = [sim.find_player_id_by_name(baseline_state, n) for n in pr.outgoing_names]
        states[pr.proposal_id] = sim.apply_trade_and_pick(
            base_state=baseline_state,
            outgoing_player_ids=outgoing_ids,
            trade=pr,
            rookie=rookie,
        )

    return states, rookie_pick


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate charts for Knicks acquisition strategy rationality.")
    ap.add_argument(
        "--results_csv",
        type=str,
        default="outputs/reports/knicks_acquisition_results.csv",
        help="Path to simulation results CSV.",
    )
    ap.add_argument("--scnext_csv", type=str, default="scnext300boys.csv", help="Path to SCNext300 CSV.")
    ap.add_argument(
        "--out_dir",
        type=str,
        default="outputs/plots/acquisition",
        help="Output directory for figures.",
    )
    ap.add_argument("--w", type=float, default=None, help="Override w for engine evaluation (optional).")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    _ensure_dir(out_dir)

    cfg = USER_CONFIG

    # Build states for baseline and proposals
    states, rookie_pick = build_states_from_sim(cfg, Path(args.scnext_csv))
    proposals = sim.get_default_trade_proposals()
    # Build a lookup for proposal details (outgoing/incoming/partner)
    proposal_details = {pr.proposal_id: pr for pr in proposals}

    # Load engine outputs (expected profit / CVaR) if available
    results_path = Path(args.results_csv)
    df_engine = pd.read_csv(results_path) if results_path.exists() else pd.DataFrame()

    # Compute deterministic metrics per scenario
    records = []
    for key, st in states.items():
        team = compute_team_metrics(cfg, st)
        comm = compute_commercial_metrics(st, wins=team["wins"])
        row = {"scenario": key, **team, **comm}
        # Add trade details for non-baseline scenarios
        if key in proposal_details:
            pr = proposal_details[key]
            row["partner_team"] = pr.partner_team
            row["outgoing_players"] = "; ".join(pr.outgoing_names)
            row["incoming_description"] = "; ".join([f"{p.name} (${p.salary_m}M)" for p in pr.incoming])
            row["draft_assets_detail"] = "; ".join(pr.draft_assets)
            row["cash_consideration_m"] = pr.cash_consideration_m
        else:
            row["partner_team"] = ""
            row["outgoing_players"] = ""
            row["incoming_description"] = ""
            row["draft_assets_detail"] = ""
            row["cash_consideration_m"] = 0.0
        records.append(row)

    df = pd.DataFrame(records)

    # Merge engine outputs for T1/T2/T3 (baseline from engine is not in CSV)
    if not df_engine.empty:
        df_engine2 = df_engine[[
            "proposal_id",
            "expected_profit_m",
            "cvar_profit_m",
            "objective_value",
            "delta_expected_profit_m",
            "delta_cvar_profit_m",
            "delta_objective",
            "incoming_players",
            "draft_assets",
        ]].copy()
        df_engine2 = df_engine2.rename(columns={"proposal_id": "scenario"})
        df = df.merge(df_engine2, on="scenario", how="left")

    # Friendly ordering
    order = ["Baseline", "T1", "T2", "T3"]
    df["scenario"] = pd.Categorical(df["scenario"], categories=order, ordered=True)
    df = df.sort_values("scenario").reset_index(drop=True)

    # ----------------------------
    # Figure A: Team Strength & Wins (SCI style)
    # ----------------------------
    fig, ax = plt.subplots(figsize=(7, 4.5))
    x = np.arange(len(df))
    bar_colors = [COLORS["baseline"], COLORS["t1"], COLORS["t2"], COLORS["t3"]]

    bars = ax.bar(x, df["wins"], width=0.55, color=bar_colors, edgecolor=COLORS["dark"], linewidth=0.6)
    ax2 = ax.twinx()
    ax2.plot(x, df["s_sat"], marker="o", color=COLORS["accent"], markersize=8,
             markerfacecolor="white", markeredgewidth=1.5, linestyle="-", linewidth=1.4, label=r"$S_{\mathrm{sat}}$")
    ax2.axhline(y=cfg.S_min, color=COLORS["danger"], linestyle="--", linewidth=1.2, alpha=0.85, label=r"$S_{\min}$")

    ax.set_xticks(x)
    ax.set_xticklabels(df["scenario"].astype(str), fontsize=10)
    ax.set_ylabel("Projected Wins", fontsize=11)
    ax.set_ylim(df["wins"].min() - 1.5, df["wins"].max() + 1.5)
    ax2.set_ylabel(r"Competitiveness $S_{\mathrm{sat}}$", fontsize=11)
    ax2.set_ylim(0.97, 1.0)
    ax.set_xlabel("Scenario", fontsize=11)
    ax.set_title("(a) On-Court Impact: Wins and Competitiveness", fontsize=12, pad=10)

    # Combined legend
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax2.legend(h2, l2, loc="lower right", fontsize=9)

    plt.tight_layout()
    fig.savefig(out_dir / "figA_wins_competitiveness.png", facecolor="white")
    fig.savefig(out_dir / "figA_wins_competitiveness.pdf", facecolor="white")
    plt.close(fig)

    # ----------------------------
    # Figure B: Team Strength Decomposition (SCI style)
    # ----------------------------
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(x, df["ts_raw"], marker="o", color=COLORS["t1"], markerfacecolor="white", markeredgewidth=1.5, label=r"$TS_{\mathrm{raw}}$")
    ax.plot(x, df["ts_adj"], marker="s", color=COLORS["t2"], markerfacecolor="white", markeredgewidth=1.5, label=r"$TS_{\mathrm{adj}}$")
    ax.set_xticks(x)
    ax.set_xticklabels(df["scenario"].astype(str), fontsize=10)
    ax.set_xlabel("Scenario", fontsize=11)
    ax.set_ylabel("Team Strength Index", fontsize=11)
    ax.set_title("(b) Team Strength: Raw vs Adjusted", fontsize=12, pad=10)
    ax.legend(loc="lower right", fontsize=9)
    plt.tight_layout()
    fig.savefig(out_dir / "figB_team_strength.png", facecolor="white")
    fig.savefig(out_dir / "figB_team_strength.pdf", facecolor="white")
    plt.close(fig)

    # ----------------------------
    # Figure C: Commercial Value (Revenue Decomposition, SCI style)
    # ----------------------------
    fig, ax = plt.subplots(figsize=(7, 4.5))
    modulated = df["modulated_m"].to_numpy()
    star = df["star_m"].to_numpy()

    ax.bar(x, modulated, width=0.55, color=COLORS["light"], edgecolor=COLORS["dark"], linewidth=0.6, label="Modulated Revenue")
    ax.bar(x, star, width=0.55, bottom=modulated, color=COLORS["accent"], edgecolor=COLORS["dark"], linewidth=0.6, label="Star Revenue")

    ax.set_xticks(x)
    ax.set_xticklabels(df["scenario"].astype(str), fontsize=10)
    ax.set_xlabel("Scenario", fontsize=11)
    ax.set_ylabel("Monthly Revenue (\\$M)", fontsize=11)
    ax.set_title("(c) Commercial Impact: Revenue Decomposition", fontsize=12, pad=10)
    ax.legend(loc="upper left", fontsize=9)

    totals = modulated + star
    for i, t in enumerate(totals):
        ax.text(i, t + 0.15, f"{t:.2f}", ha="center", va="bottom", fontsize=9, color=COLORS["dark"])

    plt.tight_layout()
    fig.savefig(out_dir / "figC_revenue_decomposition.png", facecolor="white")
    fig.savefig(out_dir / "figC_revenue_decomposition.pdf", facecolor="white")
    plt.close(fig)

    # ----------------------------
    # Figure D: Profit Comparison (SCI style)
    # ----------------------------
    fig, ax = plt.subplots(figsize=(7, 4.5))

    ax.plot(x, df["profit_m"], marker="o", color=COLORS["baseline"], markerfacecolor="white", markeredgewidth=1.5,
            label="Deterministic Profit")
    if "expected_profit_m" in df.columns:
        ax.plot(x, df["expected_profit_m"], marker="s", color=COLORS["t3"], markerfacecolor="white", markeredgewidth=1.5,
                label=r"$\mathbb{E}[\mathrm{Profit}]$")
    if "cvar_profit_m" in df.columns:
        ax.plot(x, df["cvar_profit_m"], marker="^", color=COLORS["danger"], markerfacecolor="white", markeredgewidth=1.5,
                label=r"$\mathrm{CVaR}_{95\%}$")

    ax.axhline(y=0, color=COLORS["light"], linestyle=":", linewidth=1.2)
    ax.set_xticks(x)
    ax.set_xticklabels(df["scenario"].astype(str), fontsize=10)
    ax.set_xlabel("Scenario", fontsize=11)
    ax.set_ylabel("Profit (\\$M)", fontsize=11)
    ax.set_title("(d) Financial Impact: Profit and Tail Risk", fontsize=12, pad=10)
    ax.legend(loc="best", fontsize=9)

    plt.tight_layout()
    fig.savefig(out_dir / "figD_profit_risk.png", facecolor="white")
    fig.savefig(out_dir / "figD_profit_risk.pdf", facecolor="white")
    plt.close(fig)

    # ----------------------------
    # Figure E: Rationality Map (SCI style scatter)
    # ----------------------------
    fig, ax = plt.subplots(figsize=(6, 5))

    for idx, r in df.iterrows():
        scen = str(r["scenario"])
        color = COLORS["baseline"] if scen == "Baseline" else COLORS[scen.lower()]
        ax.scatter(r["wins"], r["total_revenue_m"], s=140, color=color, edgecolors=COLORS["dark"], linewidths=0.8, zorder=3, alpha=0.9)
        ax.annotate(scen, (r["wins"], r["total_revenue_m"]), textcoords="offset points", xytext=(6, 5), fontsize=9, color=COLORS["dark"])

    ax.set_xlabel("Projected Wins", fontsize=11)
    ax.set_ylabel("Monthly Revenue (\\$M)", fontsize=11)
    ax.set_title("(e) Rationality Map: Revenue vs Wins", fontsize=12, pad=10)

    plt.tight_layout()
    fig.savefig(out_dir / "figE_revenue_vs_wins.png", facecolor="white")
    fig.savefig(out_dir / "figE_revenue_vs_wins.pdf", facecolor="white")
    plt.close(fig)

    # ----------------------------
    # Figure F: Delta Objective Bar (new, SCI style)
    # ----------------------------
    if "delta_objective" in df.columns:
        df_trade = df[df["scenario"] != "Baseline"].copy()
        fig, ax = plt.subplots(figsize=(5.5, 4))
        x_t = np.arange(len(df_trade))
        bar_colors_t = [COLORS["t1"], COLORS["t2"], COLORS["t3"]][:len(df_trade)]
        ax.bar(x_t, df_trade["delta_objective"], width=0.5, color=bar_colors_t, edgecolor=COLORS["dark"], linewidth=0.6)
        ax.axhline(y=0, color=COLORS["dark"], linestyle="-", linewidth=0.8)
        ax.set_xticks(x_t)
        ax.set_xticklabels(df_trade["scenario"].astype(str), fontsize=10)
        ax.set_xlabel("Trade Scenario", fontsize=11)
        ax.set_ylabel(r"$\Delta$ Objective Value", fontsize=11)
        ax.set_title("(f) Objective Improvement over Baseline", fontsize=12, pad=10)
        for i, v in enumerate(df_trade["delta_objective"]):
            ax.text(i, v + 0.002, f"+{v:.3f}", ha="center", va="bottom", fontsize=9, color=COLORS["dark"])
        plt.tight_layout()
        fig.savefig(out_dir / "figF_delta_objective.png", facecolor="white")
        fig.savefig(out_dir / "figF_delta_objective.pdf", facecolor="white")
        plt.close(fig)

    # Save a summary table for paper/report
    df_out = df.copy()
    df_out.to_csv(out_dir / "acquisition_metrics_summary.csv", index=False, encoding="utf-8-sig")

    print("=" * 80)
    print("Knicks Acquisition Strategy Analysis")
    print("=" * 80)
    print(f"Draft selection constraint: RK in [{sim.PICK21_RK_MIN}, {sim.PICK21_RK_MAX}]")
    print(f"Selected rookie: {rookie_pick.name} | POS={rookie_pick.pos} | RK={rookie_pick.rank} | Grade={rookie_pick.grade:.0f}")
    print(f"Saved figures to: {out_dir.resolve()}")
    print(f"Saved metrics table: {(out_dir / 'acquisition_metrics_summary.csv').resolve()}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
