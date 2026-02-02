#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""simulate_knicks_acquisition_strategy.py

Simulate New York Knicks (2026-27) acquisition strategy using the existing RH-SMIP engine.

Goals
- Trade Karl-Anthony Towns ("Towns") under cap / apron constraints.
- Obtain the 1st round #21 pick and select one prospect from SCNext 300 CSV.

Notes
- This script implements a light "market execution layer" on top of Task-1 valuation:
  it evaluates candidate actions by \Delta V = V(R \oplus x) - V(R).
- The engine's native decision variables do not encode player-specific trades.
  Therefore, we model trades by directly modifying the roster state and re-solving.

All console output is English.
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from run_engine import USER_CONFIG, convert_config_to_params, create_initial_state
from src.core.state import PlayerState, State
from src.core.types import Position
from src.engine.engine import NYKADMSEngine, EngineConfig


# Draft range constraint for the 1st round #21 pick
PICK21_RK_MIN = 18
PICK21_RK_MAX = 30


# ----------------------------
# Prospect parsing
# ----------------------------

def _clean_player_name(raw: str) -> str:
    # ESPN table cell often contains "Video | Scouts Report" suffix.
    raw = str(raw)
    raw = raw.replace("\u00a0", " ")
    raw = re.sub(r"Video\s*\|\s*Scouts\s*Report", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\s+", " ", raw).strip()
    return raw


def load_scnext300_csv(path: Path) -> pd.DataFrame:
    """Load the ESPN-exported CSV robustly.

    The current CSV may contain an extra numeric header row (0,1,2,...).
    """
    df = pd.read_csv(path)

    # If columns are numeric strings ("0","1",...), re-read with header on the next row.
    if all(re.fullmatch(r"\d+", str(c)) for c in df.columns):
        df = pd.read_csv(path, header=1)

    # Normalize column names
    df.columns = [str(c).strip().upper() for c in df.columns]

    required = {"RK", "PLAYER", "POS", "GRADE"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"SCNext CSV missing columns: {sorted(missing)}")

    df = df.copy()
    df["PLAYER"] = df["PLAYER"].map(_clean_player_name)

    # Coerce numeric columns
    df["RK"] = pd.to_numeric(df["RK"], errors="coerce")
    df["GRADE"] = pd.to_numeric(df["GRADE"], errors="coerce")
    df = df.dropna(subset=["RK", "PLAYER", "POS", "GRADE"]).reset_index(drop=True)

    return df


@dataclass(frozen=True)
class Prospect:
    rank: int
    name: str
    pos: str
    grade: float
    school: str


def select_pick_21_prospect(df: pd.DataFrame, preferred_positions: Optional[List[str]] = None) -> Prospect:
    """Pick one prospect for the #21 pick.

    Heuristic:
    - Prefer wings (SF/SG) or stretch bigs (PF/C) depending on roster need.
    - Among candidates, maximize grade; tie-break by better rank.

    This is a *simulation policy*; adjust as needed.
    """
    preferred_positions = preferred_positions or ["SF", "SG", "PF", "C", "PG"]

    df2 = df.copy()
    df2["POS"] = df2["POS"].astype(str).str.upper().str.strip()

    # HARD constraint: #21 must be selected from RK in [18, 30]
    df2 = df2[(df2["RK"] >= PICK21_RK_MIN) & (df2["RK"] <= PICK21_RK_MAX)].copy()

    # Drop already-committed players if SCHOOL contains "Signed" or "Committed" (common ESPN formatting)
    # This keeps the choice more realistic for draft availability.
    if "SCHOOL" in df2.columns:
        school_text = df2["SCHOOL"].astype(str)
        available_mask = ~school_text.str.contains(r"\bSIGNED\b|\BCOMMITTED\b", case=False, regex=True)
        df2 = df2[available_mask]

    if df2.empty:
        raise ValueError(
            f"No eligible prospects found with RK in [{PICK21_RK_MIN}, {PICK21_RK_MAX}] after availability filtering."
        )

    # Score by position preference then grade then rank
    pos_priority = {p: i for i, p in enumerate(preferred_positions)}
    df2["_POS_PRI"] = df2["POS"].map(lambda p: pos_priority.get(p, 999))
    df2 = df2.sort_values(by=["_POS_PRI", "GRADE", "RK"], ascending=[True, False, True])

    row = df2.iloc[0]
    return Prospect(
        rank=int(row["RK"]),
        name=str(row["PLAYER"]),
        pos=str(row["POS"]),
        grade=float(row["GRADE"]),
        school=str(row.get("SCHOOL", "")),
    )


# ----------------------------
# Trade modeling
# ----------------------------

@dataclass(frozen=True)
class IncomingPlayerSpec:
    player_id: str
    name: str
    position: Position
    age: int
    pps: float
    durability: float
    salary_m: float
    remaining_years: int
    brand: Optional[float] = None


@dataclass(frozen=True)
class TradeProposal:
    proposal_id: str
    partner_team: str
    outgoing_names: List[str]
    incoming: List[IncomingPlayerSpec]
    draft_assets: List[str]
    cash_consideration_m: float
    notes: str


def get_default_trade_proposals() -> List[TradeProposal]:
    """Default set of cap-aware, win-preserving trade ideas.

    These are *scenario templates* for the project model (not claims about real-world availability).
    The main goal is to keep on-court strength from collapsing when moving off a max-salary big.
    """
    # Goal: improve TS (wins) and commercial value without touching core stars.
    # All scenarios keep the #21 pick (still used in the simulation) and focus on role-player consolidation.
    # These are model-driven templates, not claims about real-world availability.
    return [
        TradeProposal(
            proposal_id="T1",
            partner_team="Oklahoma City Thunder",
            outgoing_names=["Dillon Jones", "Trey Jemison III"],
            incoming=[
                IncomingPlayerSpec(
                    "OKC_KENNARD",
                    "Luke Kennard",
                    Position.SG,
                    29,
                    84,
                    82,
                    4.0,
                    1,
                    78.0,
                ),
            ],
            draft_assets=["(Keep) 2026 1st (#21)", "(Receive) 2027 2nd"],
            cash_consideration_m=1.0,
            notes=(
                "Plan: turn a low-impact $10M slot into cap relief + an elite-spacing guard and a 2RP (keep #21). "
                "On-court: replaces low-PPS minutes with higher-PPS shooting, improving TS_raw. "
                "Commercial: protects wins-driven revenue (via S_sat) and increases star/brand contribution at low cost."
            ),
        ),
        TradeProposal(
            proposal_id="T2",
            partner_team="Utah Jazz",
            outgoing_names=["Jordan Clarkson", "Kevin McCullar Jr."],
            incoming=[
                IncomingPlayerSpec(
                    "UTA_ONEALE",
                    "Royce O'Neale",
                    Position.SF,
                    31,
                    83,
                    80,
                    9.0,
                    2,
                    76.0,
                ),
            ],
            draft_assets=["(Keep) 2026 1st (#21)", "(Receive) 2028 2nd"],
            cash_consideration_m=0.5,
            notes=(
                "Plan: upgrade rotation fit by swapping a bench-usage guard for a 3-and-D wing (keep #21). "
                "On-court: wing defense + spacing keeps TS_adj stable while maintaining high S_sat. "
                "Commercial: preserves wins (broadcast/gate) and keeps a recognizable veteran on the roster."
            ),
        ),
        TradeProposal(
            proposal_id="T3",
            partner_team="San Antonio Spurs",
            outgoing_names=["Mitchell Robinson", "Ariel Hukporti"],
            incoming=[
                IncomingPlayerSpec(
                    "SAS_STRETCH5",
                    "Stretch 5",
                    Position.C,
                    27,
                    86,
                    80,
                    12.0,
                    2,
                    72.0,
                ),
            ],
            draft_assets=["(Keep) 2026 1st (#21)", "(Receive) 2027 2nd"],
            cash_consideration_m=0.5,
            notes=(
                "Plan: consolidate center depth into a higher-PPS two-way/stretch big (keep #21). "
                "On-court: improves TS_raw in the starter minutes band while keeping chemistry intact (offseason move). "
                "Commercial: slight wins uplift boosts TV/Gate/Merch via S_sat and keeps star revenue stable."
            ),
        ),
    ]


def enrich_state_from_roster_csv(state: State, roster_csv_path: Path) -> None:
    """Attach skill decomposition and brand values to the existing State roster.

    This improves "commercial value" modeling without modifying the core engine.
    """
    if not roster_csv_path.exists():
        return

    df = pd.read_csv(roster_csv_path)
    if "player_id" not in df.columns:
        return

    df = df.set_index("player_id")
    for pid, p in state.roster.items():
        if pid not in df.index:
            continue
        row = df.loc[pid]
        # Populate Table-1 attributes if available
        for attr, col in [
            ("offense", "O"),
            ("impact", "I"),
            ("playmaking", "P"),
            ("defense", "D"),
            ("rebounding", "R"),
            ("athleticism", "A"),
            ("brand", "B"),
            ("expected_minutes", "expected_minutes"),
        ]:
            if col in df.columns and pd.notna(row.get(col)):
                setattr(p, attr, float(row[col]))


def find_player_id_by_name(state: State, name_substring: str) -> str:
    for pid, p in state.roster.items():
        if name_substring.lower() in p.name.lower():
            return pid
    raise KeyError(f"Player not found in roster: {name_substring}")


def clone_state(state: State) -> State:
    return state.copy()


def apply_trade_and_pick(
    base_state: State,
    outgoing_player_ids: List[str],
    trade: TradeProposal,
    rookie: IncomingPlayerSpec,
    *,
    offseason: bool = True,
) -> State:
    s = clone_state(base_state)

    # Remove outgoing players
    for outgoing_player_id in outgoing_player_ids:
        if outgoing_player_id in s.roster:
            del s.roster[outgoing_player_id]

    # Add incoming players
    for inc in trade.incoming:
        s.roster[inc.player_id] = PlayerState(
            player_id=inc.player_id,
            name=inc.name,
            position=inc.position,
            age=inc.age,
            experience=max(1, inc.age - 19),
            pps=float(inc.pps),
            potential=0.95 if inc.age >= 25 else 1.10,
            durability=float(inc.durability),
            salary=float(inc.salary_m),
            remaining_years=int(inc.remaining_years),
            brand=inc.brand,
        )

    # Add rookie (#21)
    s.roster[rookie.player_id] = PlayerState(
        player_id=rookie.player_id,
        name=rookie.name,
        position=rookie.position,
        age=rookie.age,
        experience=0,
        pps=float(rookie.pps),
        potential=1.25,
        durability=float(rookie.durability),
        salary=float(rookie.salary_m),
        remaining_years=int(rookie.remaining_years),
        brand=rookie.brand,
    )

    # Cash consideration (simple proxy for future pick value / liquidity effects)
    s.finance.cash = float(s.finance.cash + trade.cash_consideration_m)

    # Chemistry handling
    # For next-season planning, treat moves as occurring in the offseason by default,
    # so we do not hard-reset roster stability to 0 (which can unrealistically dominate).
    s.chemistry.roster_changes += 1
    if not offseason:
        s.chemistry.days_stable = 0

    return s


def is_trade_cap_feasible(state: State) -> Tuple[bool, str]:
    # Hard apron check (project uses finance.apron as hard cap)
    if state.total_salary > state.finance.apron + 1e-9:
        return False, f"Apron violated: total_salary={state.total_salary:.2f} > apron={state.finance.apron:.2f}"

    # Minimum cash constraint is enforced in optimization, but we can pre-check here
    if state.finance.cash < 0:
        return False, f"Negative cash after trade: cash={state.finance.cash:.2f}"

    return True, "OK"


def is_salary_match_plausible(outgoing_salary_m: float, incoming_salary_m: float) -> Tuple[bool, str]:
    """Very lightweight NBA-trade plausibility screen.

    The project engine does not model CBA trade exceptions. We use a conservative
    check to avoid obviously impossible proposals.

    Rule of thumb (simplified): incoming <= outgoing * 1.10 + 5.
    """
    limit = outgoing_salary_m * 1.10 + 5.0
    if incoming_salary_m <= limit + 1e-9:
        return True, "OK"
    return False, f"Salary match failed: incoming={incoming_salary_m:.2f} > limit={limit:.2f} (outgoing={outgoing_salary_m:.2f})"


# ----------------------------
# Evaluation (Task-1 engine)
# ----------------------------

@dataclass(frozen=True)
class EvalRow:
    scenario: str
    proposal_id: str
    partner_team: str
    rookie_name: str
    rookie_pos: str
    rookie_grade: float
    total_salary_m: float
    cash_m: float
    objective_value: float
    expected_profit_m: float
    cvar_profit_m: float
    w_used: float
    cap_feasible: bool
    cap_message: str
    outgoing_salary_m: float
    incoming_salary_m: float
    salary_match_feasible: bool
    salary_match_message: str
    incoming_players: str
    draft_assets: str


def evaluate_state(engine: NYKADMSEngine, state: State, w: float) -> Tuple[float, float, float]:
    result = engine.solve(state=state, w=w)
    return float(result.objective_value), float(result.expected_profit), float(result.cvar_profit)


def grade_to_rookie_pps(grade: float) -> float:
    # Map ESPN grade (~80-100) to our PPS (~55-85) for a rookie.
    return float(np.clip(grade - 12.0, 55.0, 85.0))


def pos_to_position_enum(pos: str) -> Position:
    pos = str(pos).upper().strip()
    if pos in ("PG", "SG", "SF", "PF", "C"):
        return Position[pos]
    # default wing
    return Position.SF


def main() -> int:
    parser = argparse.ArgumentParser(description="Knicks 2026-27 acquisition simulation (trade + draft).")
    parser.add_argument("--months", type=int, default=1, help="Months horizon for quick valuation (default: 1).")
    parser.add_argument("--fast", action="store_true", help="Fast mode: fewer scenarios and w points.")
    parser.add_argument("--scnext_csv", type=str, default="scnext300boys.csv", help="Path to SCNext300 CSV.")
    parser.add_argument(
        "--out",
        type=str,
        default="outputs/reports/knicks_acquisition_results.csv",
        help="Output CSV path.",
    )
    args = parser.parse_args()

    # Config (reuse run_engine.py config to stay consistent with the model)
    cfg = USER_CONFIG

    if args.fast:
        cfg.n_scenarios = 20
        cfg.w_grid_step = 0.5
        cfg.bundle_max_iter = 10

    # Load baseline state
    baseline_state = create_initial_state(cfg)
    # Attach richer attributes (skills + brand) for finance/performance realism
    enrich_state_from_roster_csv(baseline_state, Path("data") / "nyk_roster_2026.csv")

    # No fixed outgoing player; each proposal defines its own outgoing_names.

    # Load SCNext data and select rookie
    scnext_path = Path(args.scnext_csv)
    if not scnext_path.exists():
        raise FileNotFoundError(f"SCNext CSV not found: {scnext_path}")

    df_sc = load_scnext300_csv(scnext_path)

    # Roster need heuristic: after trading Brunson (PG), prefer a wing or guard.
    rookie_pick = select_pick_21_prospect(df_sc, preferred_positions=["SF", "SG", "PF", "C", "PG"])
    rookie_pps = grade_to_rookie_pps(rookie_pick.grade)
    rookie = IncomingPlayerSpec(
        player_id=f"R21_{re.sub(r'[^A-Za-z0-9]+', '_', rookie_pick.name)[:20]}",
        name=f"{rookie_pick.name} (Rookie #21)",
        position=pos_to_position_enum(rookie_pick.pos),
        age=19,
        pps=rookie_pps,
        durability=85.0,
        salary_m=3.0,
        remaining_years=4,
        brand=40.0,
    )

    # Define trade proposals (explicit targets + #21 pick; screened by cap + salary match)
    proposals = get_default_trade_proposals()

    # Initialize engine
    params = convert_config_to_params(cfg)
    engine = NYKADMSEngine(EngineConfig(use_dro=True, use_cvar=True, use_grid_search=True, verbose=False, save_history=False))
    engine.load_inputs(params)

    # Generate scenarios for all possible player IDs (baseline + hypothetical)
    player_ids = set(baseline_state.roster.keys())
    player_ids.add(rookie.player_id)
    for pr in proposals:
        for inc in pr.incoming:
            player_ids.add(inc.player_id)

    engine.generate_scenarios(sorted(player_ids), seed=cfg.random_seed)

    # Baseline valuation (get w*)
    baseline_result = engine.solve(state=baseline_state, w=None)
    w_star = float(engine.w_star)

    print("=" * 80)
    print("Knicks 2026-27 Acquisition Simulation")
    print("=" * 80)
    print(f"Baseline roster size: {baseline_state.roster_size}")
    print(f"Baseline total salary: ${baseline_state.total_salary:.2f}M (Apron: ${baseline_state.finance.apron:.2f}M)")
    print(f"Baseline w*: {w_star:.2f}")
    print(f"Baseline objective: {baseline_result.objective_value:.3f} | E[Profit]={baseline_result.expected_profit:.2f}M | CVaR={baseline_result.cvar_profit:.2f}M")
    print("-")
    # Print outgoing summary per proposal later
    print(
        f"Draft target (#21, RK in [{PICK21_RK_MIN},{PICK21_RK_MAX}]): {rookie_pick.name} | "
        f"POS={rookie_pick.pos} | RK={rookie_pick.rank} | Grade={rookie_pick.grade:.0f} | Modeled rookie PPS={rookie_pps:.1f}"
    )

    rows: List[EvalRow] = []

    # Evaluate each trade + rookie
    for trade in proposals:
        outgoing_ids: List[str] = [find_player_id_by_name(baseline_state, n) for n in trade.outgoing_names]
        outgoing_salary_m = float(sum(baseline_state.roster[pid].salary for pid in outgoing_ids))

        scenario_name = f"Trade {trade.proposal_id}: {', '.join(trade.outgoing_names)} -> {trade.partner_team} + Pick #21"

        next_state = apply_trade_and_pick(
            base_state=baseline_state,
            outgoing_player_ids=outgoing_ids,
            trade=trade,
            rookie=rookie,
        )

        ok, msg = is_trade_cap_feasible(next_state)

        incoming_salary = float(sum(p.salary_m for p in trade.incoming) + rookie.salary_m)
        out_salary = float(outgoing_salary_m)
        sal_ok, sal_msg = is_salary_match_plausible(out_salary, incoming_salary)

        feasible = bool(ok and sal_ok)

        if feasible:
            obj, eprof, cvar = evaluate_state(engine, next_state, w=w_star)
        else:
            obj, eprof, cvar = float("nan"), float("nan"), float("nan")

        rows.append(
            EvalRow(
                scenario=scenario_name,
                proposal_id=trade.proposal_id,
                partner_team=trade.partner_team,
                rookie_name=rookie.name,
                rookie_pos=rookie_pick.pos,
                rookie_grade=rookie_pick.grade,
                total_salary_m=float(next_state.total_salary),
                cash_m=float(next_state.finance.cash),
                objective_value=obj,
                expected_profit_m=eprof,
                cvar_profit_m=cvar,
                w_used=w_star,
                cap_feasible=feasible,
                cap_message=msg,
                outgoing_salary_m=out_salary,
                incoming_salary_m=incoming_salary,
                salary_match_feasible=sal_ok,
                salary_match_message=sal_msg,
                incoming_players="; ".join([f"{p.name} (${p.salary_m:.1f}M)" for p in trade.incoming] + [f"{rookie.name} (${rookie.salary_m:.1f}M)"]),
                draft_assets="; ".join(trade.draft_assets),
            )
        )

    df_out = pd.DataFrame([r.__dict__ for r in rows])

    # Compute deltas vs baseline (for feasible rows)
    df_out["delta_objective"] = df_out["objective_value"] - float(baseline_result.objective_value)
    df_out["delta_expected_profit_m"] = df_out["expected_profit_m"] - float(baseline_result.expected_profit)
    df_out["delta_cvar_profit_m"] = df_out["cvar_profit_m"] - float(baseline_result.cvar_profit)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df_out.to_csv(out_path, index=False, encoding="utf-8-sig")

    print("=" * 80)
    print(f"Saved results: {out_path.resolve()}")

    # Print the best feasible proposal by delta objective
    df_feas = df_out[df_out["cap_feasible"] == True].copy()  # noqa: E712
    if not df_feas.empty:
        best = df_feas.sort_values(by=["delta_objective"], ascending=False).iloc[0]
        print("Best proposal (by \u0394 objective):")
        print(f"  - Proposal: {best['proposal_id']} | Partner: {best['partner_team']}")
        print(f"  - \u0394 Objective: {best['delta_objective']:.3f}")
        print(f"  - \u0394 E[Profit]: {best['delta_expected_profit_m']:.2f}M")
        print(f"  - Total salary after move: ${best['total_salary_m']:.2f}M")
        print(f"  - Incoming package: {best['incoming_players']}")
        print(f"  - Draft assets: {best['draft_assets']}")
        print(f"  - Rookie: {best['rookie_name']} (POS={best['rookie_pos']}, Grade={best['rookie_grade']:.0f})")
    else:
        print("No feasible trade proposals under the current apron/cash constraints.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
