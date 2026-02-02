# Implementation Plan: Task 5 - Player Injury Impact Quantification

**Branch**: `001-task5-injury` | **Date**: 2026-02-02 | **Spec**: [specs/001-task5-injury/spec.md](spec.md)

## Summary

Implement quantitative injury impact analysis module for NYK-ADMS decision engine. Module evaluates three discrete injury severity scenarios (light/moderate/severe) through deterministic state updates and re-optimization of the existing rolling-horizon optimization problem. No structural changes to Task 1 optimization model; injury effects incorporated as exogenous state shocks. Outputs layered analysis (Executive Summary + Technical Detail) with dual-baseline comparison (no-injury + current state) to support management decision-making under injury crisis scenarios.

## Technical Context

**Language/Version**: Python 3.11 (conda mcm environment)  
**Primary Dependencies**: Task 1 NYK-ADMS optimization framework, numpy, scipy  
**Storage**: CSV/JSON input and output; reuses Task 1 data formats  
**Testing**: pytest with deterministic baseline comparisons (no-injury baseline, current state baseline)  
**Target Platform**: Python CLI/script within conda mcm environment  
**Project Type**: Single Python module integrated into existing Task 1 codebase  
**Performance Goals**: Injury impact analysis completes within 5 minutes for full remaining horizon T (6-12 month typical)  
**Constraints**:
- Cannot modify Task 1 optimization model structure (injury via state updates only)
- Must reuse existing state-update mechanisms (Eq. 9-14)
- Win-probability mapping f_win() must be unchanged; only team strength varies
- All decision re-solves use identical optimization engine (no approximation algorithms)

**Scale/Scope**: Single injury module with 3 severity scenarios, 2 baselines, layered output format

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Principle I: Paper 1:1 Fidelity (T5.tex)

**Status**: ✓ COMPLIANT

- ✓ All three injury scenarios fully specified in T5.tex Table (delta=0.2/0.5/0.8, recovery durations=1/3/6 months)
- ✓ All deterministic injury adjustments defined without approximation (Eq. pps_inj, pot_inj, ts_inj, ticket_rule, star_rule)
- ✓ Revenue adjustment rules hard-coded per specification
- ✓ Mathematical notation from T5.tex rigorously maintained in code comments (phi_PPS, phi_Pot, WinProb_t^inj, etc.)
- ✓ No structural model changes; injury effects via deterministic state transitions only

**Clarifications to Implementation**:
- Q1: Player selection mechanism → explicit user interface for flexibility
- Q2: Injury onset timing → default=current month, supports prospective analysis
- Q3: Re-solve scope → entire remaining horizon T with boundary transitions
- Q4: Output format → layered (Executive Summary + Technical Detail)
- Q5: Baseline comparison → dual baseline (no-injury + current state)

### Principle II: Test-Driven Development

**Status**: ✓ READY FOR PHASE 1

- Deterministic baseline comparisons enable three independent validation streams
- Three injury scenarios (light/moderate/severe) provide acceptance criteria
- Dual-baseline comparisons provide reference metrics
- Edge cases enumerated in spec; each testable via hypothetical state setup

### Principle III: Complete Input Specification (Table 1)

**Status**: ⚠ NEEDS CLARIFICATION IN PHASE 0

**Potential New Inputs**:
- Core injury player selection (User input via interface - Q1)
- Injury onset month (Clarified: default current, specify future - Q2)
- Injury severity delta: Select from {0.2, 0.5, 0.8} (Fixed scenarios per T5)
- Recovery parameters: All fixed per T5 specification table
- Baseline selection (Clarified: both no-injury and current - Q5)

**Action**: Phase 0 research will review Table 1 completeness

### Principle IV: Environment & Reproducibility

**Status**: ✓ COMPLIANT

- Python 3.11 in conda `mcm` environment
- Deterministic input processing
- Deterministic rolling-horizon updates per Eq. 9-14
- All results reproducible across machines with identical conda environment

### Principle V: Interpretable Output Semantics

**Status**: ✓ DESIGNED (implementation in Phase 1)

- **Executive Summary**: Plain-language recommendations for each injury scenario
- **Technical Detail**: Full reoptimized decision vectors with revenue profiles
- **Baseline Comparisons**: Absolute impact vs no-injury baseline; relative adjustment vs current state

---

**Gate Assessment**: ✓ PASS → Proceed to Phase 0 research

## Project Structure

### Documentation (this feature)

```
specs/001-task5-injury/
├── plan.md                      # This file
├── spec.md                      # Feature specification
├── CLARIFICATION_REPORT.md      # Clarification session results
├── research.md                  # Phase 0 output (TBD)
├── data-model.md                # Phase 1 output (TBD)
├── quickstart.md                # Phase 1 output (TBD)
└── contracts/                   # Phase 1 output (TBD)
```

### Source Code (repository root)

```
src/
├── scenarios/                   # NEW: Task 5 injury scenario module
│   ├── __init__.py
│   ├── injury.py                # InjuryScenario: deterministic parameters
│   └── adjustments.py           # InjuryAdjustment: state update functions
│
├── modules/                     # NEW: Task 5 injury analysis engine
│   ├── __init__.py
│   ├── injury_analysis.py       # InjuryAnalysisEngine: orchestrate analysis
│   ├── baseline_manager.py      # BaselineManager: compute baselines
│   ├── output_formatter.py      # OutputFormatter: layered output
│   └── comparisons.py           # ComparisonAnalyzer: dual-baseline diff
│
└── [core/, models/, engine/]    # EXISTING Task 1 structures (read-only)

tests/
├── unit/
│   ├── test_injury_scenario.py
│   ├── test_baseline_manager.py
│   └── test_output_formatter.py
│
└── integration/
    ├── test_injury_light.py
    ├── test_injury_moderate.py
    └── test_injury_severe.py
```

**Structure Decision**: Single Python module integrating into existing Task 1 codebase. New files only in `src/scenarios/` (injury model) and `src/modules/` (analysis engine). No changes to Task 1 core or existing engine files except interface calls for re-solve.

## Phase 0: Research (TBD)

**Output**: research.md will address:

1. **Injury Parameter Validation** - Confirm T5.tex Table values
2. **Task 1 Integration Points** - rolling_horizon.py API, f_win() function, data formats
3. **Baseline Computation Strategy** - No-injury vs current-state calculation methods
4. **Performance Profiling** - Re-solve timing for full horizon T

## Phase 1: Design & Implementation (Planned)

### Phase 1a: Data Model & Contracts

- **data-model.md**: Injury scenario model, state transitions, baseline definitions
- **contracts/injury_analysis.json**: API contract (input/output signatures)

### Phase 1b: MVP Implementation

**Scope**: Light injury scenario (P1) fully working; Moderate/Severe deferred with NotImplementedError

**Tasks**:
1. Integrate with Task 1 rolling-horizon engine
2. Implement deterministic injury adjustments (Eq. pps_inj, ts_inj, ticket_rule, star_rule)
3. Output light-injury Executive Summary
4. Write unit and integration tests

### Phase 1c: Quickstart & Documentation

- **quickstart.md**: Minimal example showing injury analysis workflow

## Next Steps

1. **Immediate**: Phase 0 research execution
2. **Parallel**: Phase 1a data model design
3. **Handoff**: Phase 2 `/speckit.tasks` generates detailed task breakdown

---

**Plan Status**: ✅ READY FOR PHASE 0 EXECUTION  
**Branch**: `001-task5-injury`
