# Implementation Plan - NBA Expansion Model

## Technical Context

**Feature**: `004-nba-expansion-model`
**Goal**: Implement the "Expansion Shock Module" as defined in Task 3 (T3.tex).
**Architecture**: Layered shock on top of RH-SMIP engine.
**Key Components**:
- **Params**: `ExpansionShockParams` (Las Vegas, Seattle, $\delta$, $\xi$, $\psi$).
- **Performance**: Adjust `opponent strength` ($TS^{opp}$).
- **Finance**: Adjust `Cost` (travel, density) and `Revenue` (dilution, saturation, density).
- **Valuation**: Adjust `Reservation Price` ($V^{exp}$) for expansion draft risk.

## Constitution Check

- [x] **Principle I (LaTex Notation)**: All new formulas in comments must use T3.tex notation ($\Phi^{comp}, \xi_{nat}, \psi_{rsn}$, etc.).
- [x] **Principle II (TDD)**: Must have unit tests for the shock module equations.
- [x] **Principle III (Input Table)**: Expansion parameters are fixed in T3, effectively hardcoded or config-driven.
- [x] **Principle IV (Env)**: Conda `mcm`.
- [x] **Principle V (Explainable)**: Outputs must show the "delta" caused by expansion.

## Gates & Checks

- [x] **Gate 1**: Spec defined? Yes.
- [x] **Gate 2**: Formulas clear? Yes (from T3.tex).
- [ ] **Gate 3**: Research complete? (Need to verify existing code structure for injection points).

## Phase 0: Research & Discovery

### Unknowns & Clarifications
- [ ] **Injection Point for `Expansion Mode`**: How to pass the "expansion enabled" flag through the engine?
- [ ] **Data Structures**: Where are `travel_distance` and `competitor_density` currently stored?
- [ ] **Valuation Logic**: Where is the current player reservation price calculated?

## Phase 1: Design & Data Model

### Data Structures
- **Global Config**: Add `EXPANSION_MODE` (bool).
- **Params**: `ExpansionParams` dataclass.

### Function Signatures (Draft)
- `compute_expansion_opponent_strength(...)`
- `compute_expansion_costs(...)`
- `compute_expansion_revenues(...)`
- `compute_expansion_adjusted_value(...)`

## Phase 2: Implementation Steps

### Step 1: Core Parameters & Config
- Create `src/core/expansion_params.py` with T3 constants.
- Update `src/core/params.py` or `src/core/state.py` to hold expansion state.

### Step 2: Performance Model Updates
- Modify `src/models/performance.py` (or wrapper) to adjust win probability/opponent strength.
- Implement $\delta$ factors for weak teams.

### Step 3: Finance Model Updates
- Modify `src/models/finance.py`.
- Implement Formulas for:
    - $Cost^{travel}$ (Distance based)
    - $Cost^{staff}, Cost^{ops}$ (Density $\Phi^{comp}$ based)
    - $TV^{nat}$ (Dilution)
    - $TV^{rsn}, TV^{str}, Gate, Merch, Spon$ (Density/Saturation adj)

### Step 4: Valuation & Draft Risk
- Modify player valuation logic (likely in `src/models/valuation.py` or `solver/bundle.py` if inline).
- Implement Top-8 protection heuristic.
- Implement $V^{exp}$ calculation.

### Step 5: Integration & Execution
- Create `scripts/run_expansion_scenario.py` or update `run_engine.py` to accept `--expansion` flag.
- Ensure solver uses adjusted values.

## Verification Plan

### Automated Tests
- `tests/unit/test_expansion_math.py`: Verify all T3 formulas matches paper.
- `tests/integration/test_expansion_shock.py`: Run full engine with expansion to see if it solves.

### Validation
- Compare Baseline Profit vs Expansion Profit.
- Verify "Strategy Shift" (qualitative check).
