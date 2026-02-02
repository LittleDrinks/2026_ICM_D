# Task Breakdown: Task 5 - Player Injury Impact Quantification

**Feature Branch**: `001-task5-injury`  
**Specification**: [spec.md](spec.md)  
**Implementation Plan**: [plan.md](plan.md)  
**Status**: Ready for Development  

## Overview

This document breaks down the Task 5 feature specification into independently implementable and testable tasks. The implementation is organized by user story (injury severity scenarios) with minimal viable product (MVP) focused on light injury (P1). Moderate and severe injury scenarios (P2, P3) are deferred to Phase 2 with NotImplementedError declarations.

## Development Phases & Task Organization

### Phase 1: Project Setup (Initialization)

Foundation tasks for project structure and dependency management.

- [ ] T001 Create project directory structure per implementation plan (src/scenarios/, src/modules/, tests/)
- [ ] T002 [P] Create __init__.py files for all new modules (scenarios/, modules/)
- [ ] T003 Update environment.yml with any new dependencies (if needed beyond Task 1)
- [ ] T004 Create .gitignore entries for outputs/ and temporary files
- [ ] T005 [P] Add src/scenarios/__init__.py with module exports
- [ ] T006 [P] Add src/modules/__init__.py with module exports

**Completion Criteria**: Directory structure matches plan.md; all __init__.py files present; imports functional

---

### Phase 2: Foundational (Blocking Prerequisites)

Integration and design tasks that must complete before user story implementation.

#### Task 1 Integration & Validation

- [ ] T101 Analyze src/engine/rolling_horizon.py API to confirm state injection mechanism
  - **Output**: Integration notes in research.md (Phase 0 deliverable expectation)
  - **Verification**: Can identify re-solve entry point and state update flow

- [ ] T102 [P] Confirm win-probability function f_win() signature and immutability requirement
  - **Output**: Documented function signature and behavior in research.md
  - **Verification**: f_win() unchanged across injury scenarios

- [ ] T103 Validate Table 1 input requirements for injury module (player selection, onset month, delta)
  - **Output**: Confirmed Table 1 coverage or identified missing input categories
  - **Verification**: research.md documents input gaps (if any)

- [ ] T104 [P] Performance profiling: Measure re-solve time for baseline + 3 scenarios
  - **Output**: Timing report in research.md (target <5 min for full horizon T)
  - **Verification**: Confirms computational feasibility

#### Data Model Design (Phase 1a Output)

- [ ] T201 Design InjuryScenario class structure (delta, phi_PPS, phi_Pot, recovery_duration)
  - **File**: src/scenarios/injury.py (skeleton)
  - **Output**: Class hierarchy with 3 fixed parameter sets
  - **Acceptance**: Matches T5.tex Table; no external parameterization

- [ ] T202 [P] Design InjuryAdjustment function set (update_pps_injury, compute_team_strength_adj, adjust_revenue)
  - **File**: src/scenarios/adjustments.py (skeleton)
  - **Output**: Function signatures per mathematical equations in T5.tex
  - **Acceptance**: Each function maps directly to T5 equation (Eq. pps_inj, ts_inj, ticket_rule, star_rule)

- [ ] T203 [P] Design BaselineManager class (compute_no_injury_baseline, compute_current_state_baseline)
  - **File**: src/modules/baseline_manager.py (skeleton)
  - **Output**: Class structure with clear baseline computation flows
  - **Acceptance**: Supports dual-baseline comparison as per clarification Q5

- [ ] T204 [P] Design OutputFormatter class (render_executive_summary, render_technical_detail, format_comparison)
  - **File**: src/modules/output_formatter.py (skeleton)
  - **Output**: Method signatures for layered output generation
  - **Acceptance**: Separates executive-level output from technical-level output

#### API & Contract Definition (Phase 1a Output)

- [ ] T301 Define injury_analysis.json contract: input schema (player_id, delta, onset_month)
  - **File**: specs/001-task5-injury/contracts/injury_analysis.json
  - **Output**: JSON schema with field descriptions and validation rules
  - **Acceptance**: Covers all clarification decisions (Q1-Q2 player selection + timing)

- [ ] T302 [P] Define output schema for executive_summary + technical_detail
  - **File**: specs/001-task5-injury/contracts/output_format.json
  - **Output**: Nested JSON structure for layered output
  - **Acceptance**: Specifies fields for management vs analytical stakeholders

- [ ] T303 [P] Document InjuryAnalysisEngine orchestration interface
  - **File**: specs/001-task5-injury/contracts/engine_interface.md
  - **Output**: Public method signatures and calling conventions
  - **Acceptance**: Enables clear separation between engine and Task 1 rolling_horizon.py

**Completion Criteria**: All skeletons created; API contracts finalized; integration points validated

---

### Phase 3: User Story 1 - Light Injury Impact Assessment (Priority P1)

Implement minimal viable product: light injury scenario (delta=0.2, 1-month recovery, star-revenue unchanged).

**Story Goal**: Enable management to quickly assess impact of light injury and understand decision adjustments one month into recovery.

**Independent Test Criteria**: Light injury scenario can be fully tested in isolation. Reoptimization with reduced PPS (phi_PPS=0.9) should produce valid decision vector. Ticket revenue should decrease proportionally; star-revenue should remain unchanged. All edge cases in light-injured state handled gracefully.

#### Core Implementation (MVP Light Scenario)

- [ ] T401 [P] Implement InjuryScenario class with 3 fixed parameter sets
  - **File**: src/scenarios/injury.py
  - **Implementation**: Class __init__, parameter validation, getters for delta/phi_PPS/phi_Pot/duration
  - **Tests**: test_injury_scenario.py::test_injury_scenario_light_creation
  - **Acceptance**: T5.tex Table parameter values correctly loaded; no external parameterization

- [ ] T402 [P] Implement update_pps_injury function (Eq. pps_inj)
  - **File**: src/scenarios/adjustments.py
  - **Implementation**: PPS_i*,t^inj = phi_PPS(delta) * PPS_i*,t
  - **Tests**: test_injury_scenario.py::test_update_pps_light
  - **Acceptance**: Correctly scales PPS by phi_PPS=0.9 for light injury; no other players affected

- [ ] T403 [P] Implement update_potential_injury function (Eq. pot_inj)
  - **File**: src/scenarios/adjustments.py
  - **Implementation**: Pot_i*,t^inj = phi_Pot(delta) * Pot_i*,t
  - **Tests**: test_injury_scenario.py::test_update_potential_light
  - **Acceptance**: Potential scales by phi_Pot=1.0 for light (unchanged); correct for moderate/severe deferred

- [ ] T404 [P] Implement compute_team_strength_adj function (Eq. ts_inj)
  - **File**: src/scenarios/adjustments.py
  - **Implementation**: TS_t^inj = TS_t - w_i*(1-phi_PPS(delta))*PPS_i*,t
  - **Tests**: test_injury_scenario.py::test_team_strength_light
  - **Acceptance**: Team strength decreases by exactly contribution weight * (1-0.9) * original PPS

- [ ] T405 [P] Implement adjust_ticket_revenue function (Eq. ticket_rule)
  - **File**: src/scenarios/adjustments.py
  - **Implementation**: R_t^ticket(delta) = R_t^ticket * (WinProb_t^inj / WinProb_t)
  - **Tests**: test_injury_scenario.py::test_ticket_revenue_light
  - **Prerequisite**: WinProb_t^inj computed via f_win(TS_t^inj)
  - **Acceptance**: Ticket revenue strictly less than baseline (Proposition 1, T5.tex)

- [ ] T406 [P] Implement adjust_star_revenue function (Eq. star_rule)
  - **File**: src/scenarios/adjustments.py
  - **Implementation**: Light injury (delta=0.2) leaves star-revenue unchanged; moderate/severe apply (1-delta) multiplier
  - **Tests**: test_injury_scenario.py::test_star_revenue_light
  - **Acceptance**: Star-revenue unchanged for delta=0.2; NotImplementedError for delta=0.5/0.8 with clear TODO

- [ ] T407 [P] Implement compute_no_injury_baseline
  - **File**: src/modules/baseline_manager.py
  - **Implementation**: Re-solve rolling-horizon with all players at baseline (no injury)
  - **Tests**: test_baseline_manager.py::test_no_injury_baseline_light
  - **Prerequisite**: T101-T104 integration validation complete
  - **Acceptance**: Returns decision vector and revenue profile for healthy roster scenario

- [ ] T408 [P] Implement compute_current_state_baseline
  - **File**: src/modules/baseline_manager.py
  - **Implementation**: Freeze current monthly decisions; compute what revenue would be if injury applied
  - **Tests**: test_baseline_manager.py::test_current_state_baseline_light
  - **Acceptance**: Shows impact of injury on running operations without strategic adjustment

- [ ] T409 Implement InjuryAnalysisEngine orchestration
  - **File**: src/modules/injury_analysis.py
  - **Implementation**: Main engine class; orchestrate no-injury baseline → light injury scenario → decision comparison
  - **Tests**: test_injury_analysis.py::test_engine_light_scenario_e2e
  - **Acceptance**: Calls rolling_horizon.py 2-3 times; aggregates results; no model structure modifications

- [ ] T410 Implement render_executive_summary for light injury
  - **File**: src/modules/output_formatter.py
  - **Implementation**: Format plain-language summary: "Light injury to [player] → [revenue impact] → recommend [actions]"
  - **Tests**: test_output_formatter.py::test_executive_summary_light
  - **Acceptance**: Human-readable; includes quantified metrics (revenue %, decision changes)

- [ ] T411 [P] Implement render_technical_detail for light injury
  - **File**: src/modules/output_formatter.py
  - **Implementation**: JSON/table format; full decision vectors x_t*(0.2) with revenue profiles
  - **Tests**: test_output_formatter.py::test_technical_detail_light
  - **Acceptance**: Enables analyst validation; includes baseline comparison metrics

#### Unit Testing (MVP)

- [ ] T501 Write test_injury_scenario.py (unit tests for InjuryScenario + adjustments)
  - **File**: tests/unit/test_injury_scenario.py
  - **Test Cases**: 
    - test_injury_scenario_light_creation (parameter loading)
    - test_update_pps_light (PPS scaling)
    - test_update_potential_light (Pot unchanged for light)
    - test_team_strength_light (TS adjustment formula)
    - test_ticket_revenue_light (revenue decrease)
    - test_star_revenue_light (unchanged for light, NotImplementedError for others)
  - **Coverage**: All equations in T5.tex for light injury; moderate/severe tests raise NotImplementedError

- [ ] T502 [P] Write test_baseline_manager.py (unit tests for baseline computation)
  - **File**: tests/unit/test_baseline_manager.py
  - **Test Cases**:
    - test_no_injury_baseline_light (healthy roster reoptimization)
    - test_current_state_baseline_light (frozen decisions + injury impact)
    - test_dual_baseline_comparison_light (metric calculations between baselines)
  - **Coverage**: Both baseline modes functional for light scenario

- [ ] T503 [P] Write test_output_formatter.py (unit tests for output rendering)
  - **File**: tests/unit/test_output_formatter.py
  - **Test Cases**:
    - test_executive_summary_light (human-readable format, metrics present)
    - test_technical_detail_light (JSON structure, decision vectors, revenue profiles)
  - **Coverage**: Output format validation independent of optimization

#### Integration Testing (MVP)

- [ ] T601 Write test_injury_light.py (end-to-end light injury scenario)
  - **File**: tests/integration/test_injury_light.py
  - **Test Flow**:
    1. Load baseline NYK-ADMS state (Task 1 data)
    2. Select key player for injury
    3. Invoke InjuryAnalysisEngine with delta=0.2, onset_month=current
    4. Verify no-injury baseline generated
    5. Verify light injury decisions generated
    6. Verify current-state baseline generated
    7. Validate Executive Summary output (human-readable)
    8. Validate Technical Detail output (machine-readable)
    9. Verify Proposition 1: ticket revenue strictly decreases
    10. Verify star-revenue unchanged
  - **Acceptance Criteria**: All 10 steps pass; E2E scenario functional for light injury
  - **Test Data**: Use existing Task 1 test data or create synthetic roster

#### Documentation (MVP Light Scenario)

- [ ] T701 Create data-model.md (Phase 1a deliverable)
  - **File**: specs/001-task5-injury/data-model.md
  - **Content**:
    - InjuryScenario class hierarchy
    - InjuryAdjustment function definitions (equations mapped to Python)
    - BaselineManager dual-baseline logic
    - OutputFormatter layered output structure
  - **Acceptance**: Complete class/function reference with equation cross-references

- [ ] T702 [P] Create contracts/injury_analysis.json (formalized API)
  - **File**: specs/001-task5-injury/contracts/injury_analysis.json
  - **Content**: JSON schema for input/output; examples for light injury scenario
  - **Acceptance**: Matches clarification decisions Q1-Q5

- [ ] T703 [P] Create quickstart.md (Phase 1c deliverable)
  - **File**: specs/001-task5-injury/quickstart.md
  - **Content**:
    - Scenario: "NYK receives notification of light injury to key player X (delta=0.2, 1-month recovery)"
    - Command: Example invocation of injury analysis engine
    - Output: Sample Executive Summary output (anonymized)
    - Output: Sample Technical Detail snippet
    - Interpretation guide: How to read results
  - **Acceptance**: Clinician can understand tool usage from quickstart alone

#### Code Review & Final Validation (MVP)

- [ ] T801 Code review: Constitution compliance check
  - **Checklist**:
    - [ ] No T5.tex deviations (Principle I)
    - [ ] All mathematical comments use exact LaTeX notation from paper
    - [ ] No circular dependencies (file structure per plan.md)
    - [ ] All NotImplementedError for moderate/severe scenarios have clear TODO + Phase 2+ labels
    - [ ] Unit + integration tests pass
  - **Approval Gate**: Lead architect review + sign-off

- [ ] T802 [P] Validate output against manual calculation (small synthetic test case)
  - **Test**: Create 3-month synthetic roster; manually compute expected injury adjustments; verify engine output matches
  - **Acceptance**: Difference < 0.1% (floating-point tolerance)

- [ ] T803 [P] Performance validation (confirmed in T104)
  - **Test**: Time full E2E light injury scenario on target hardware
  - **Acceptance**: Completes in < 5 minutes for full remaining horizon

**Phase 3 Completion Criteria**: Light injury scenario fully implemented, tested, documented, and validated. Ready for stakeholder demonstration.

---

### Phase 4: User Story 2 - Moderate Injury Scenario (Priority P2)

**Status in MVP**: Deferred to Phase 2. Placeholder implementation only.

- [ ] T901 Create skeleton for moderate injury scenario (delta=0.5, 3-month recovery)
  - **File**: src/scenarios/injury.py (extend InjuryScenario)
  - **Implementation**: Add moderate parameter set; defer calculation functions to Phase 2
  - **Tests**: test_injury_scenario.py::test_injury_scenario_moderate_deferred
  - **Acceptance**: Class instantiation works; all adjustment functions raise NotImplementedError with Phase 2+ TODO

- [ ] T902 [P] Extend test_injury_moderate.py skeleton for Phase 2
  - **File**: tests/integration/test_injury_moderate.py
  - **Content**: Test cases marked as @pytest.mark.skip("Phase 2") with clear rationale
  - **Acceptance**: Test names document expectations; easy to enable when Phase 2 begins

**Phase 4 Completion Criteria**: Moderate injury scenario structure in place; no implementation; clear Phase 2 handoff expectations.

---

### Phase 5: User Story 3 - Severe Injury Scenario (Priority P3)

**Status in MVP**: Deferred to Phase 2. Placeholder implementation only.

- [ ] T1001 Create skeleton for severe injury scenario (delta=0.8, 6-month recovery)
  - **File**: src/scenarios/injury.py (extend InjuryScenario)
  - **Implementation**: Add severe parameter set; defer calculation functions to Phase 2
  - **Tests**: test_injury_scenario.py::test_injury_scenario_severe_deferred
  - **Acceptance**: Class instantiation works; all adjustment functions raise NotImplementedError with Phase 2+ TODO

- [ ] T1002 [P] Extend test_injury_severe.py skeleton for Phase 2
  - **File**: tests/integration/test_injury_severe.py
  - **Content**: Test cases marked as @pytest.mark.skip("Phase 2") with clear rationale
  - **Acceptance**: Test names document expectations; easy to enable when Phase 2 begins

**Phase 5 Completion Criteria**: Severe injury scenario structure in place; no implementation; clear Phase 2 handoff expectations.

---

### Phase 6: Polish & Cross-Cutting Concerns

Final refinements and integration validation.

- [ ] T1101 [P] Add comprehensive code comments per Constitution (LaTeX notation required)
  - **Files**: All src/scenarios/*.py and src/modules/*.py
  - **Checklist**:
    - [ ] Every function has T5.tex equation ref (e.g., "Eq. pps_inj")
    - [ ] LaTeX symbols preserved exactly (phi_PPS, phi_Pot, TS_t^inj, etc.)
    - [ ] No self-invented abbreviations or spellings
- [ ] T1102 [P] Add module-level docstrings describing role in Task 5
  - **Files**: src/scenarios/__init__.py, src/modules/__init__.py
  - **Content**: Brief narrative of injury impact analysis workflow

- [ ] T1103 Update README.md (project-level) with Task 5 section
  - **Content**: How to run injury analysis, where to find examples
  - **Acceptance**: Quick-start path clear for new developers

- [ ] T1104 [P] Create DEVELOPMENT.md (for Phase 2 handoff)
  - **Content**: 
    - Setup instructions for moderate/severe implementation
    - Moderate injury equation mapping (Eq. #)
    - Severe injury equation mapping (Eq. #)
    - Performance benchmarks from Phase 1
  - **Acceptance**: Phase 2 developer can onboard in <2 hours

- [ ] T1105 [P] Add .gitignore entries for injury module outputs
  - **File**: .gitignore
  - **Entries**: *.pyc, __pycache__/, outputs/injury_analysis_*, *.log

- [ ] T1106 Final integration test across all three injury scenarios
  - **File**: tests/integration/test_all_scenarios.py
  - **Test**: Light scenario runs fully; moderate/severe scenarios raise NotImplementedError with clear messages
  - **Acceptance**: E2E validation shows light injury works; deferred scenarios properly marked

**Phase 6 Completion Criteria**: Code polished; documentation complete; Phase 2 handoff package ready.

---

## Task Dependencies & Parallelization

### Critical Path (Sequential)

```
T001-T006 (Setup)
    ↓
T101-T104 (Foundational Integration)
    ↓
T201-T204 (Design)
    ↓
T301-T303 (API Contracts)
    ↓
T401-T411 (Implementation)
    ↓
T501-T503 (Unit Tests)
    ↓
T601 (Integration Test)
    ↓
T701-T703 (Documentation)
    ↓
T801-T803 (Review & Validation)
```

### Independent Parallel Execution

**Can run in parallel with Phase 2 setup**:
- T201-T204 (design) while T101-T104 (integration) executing
- T301-T303 (contracts) while design ongoing

**Can run in parallel with implementation**:
- T501-T503 (unit test stubs) created alongside T401-T411 implementation

**Low-priority, can defer**:
- T901-T902 (moderate scenario skeleton)
- T1001-T1002 (severe scenario skeleton)
- Can create after light scenario fully validated

### Resource Estimation

| Task Group | Est. Hours | Resource |
|-----------|-----------|----------|
| Phase 1 Setup | 2-4h | Junior dev |
| Phase 2 Foundation | 8-16h | Senior dev (Task 1 knowledge required) |
| Phase 3 Implementation (Light) | 24-40h | Mid-level dev |
| Phase 3 Testing | 16-24h | QA engineer or dev |
| Phase 3 Documentation | 8-12h | Technical writer or senior dev |
| Phase 4-5 Skeletons | 4-8h | Mid-level dev |
| Phase 6 Polish | 8-12h | Senior dev |
| **Total MVP (Light Scenario)** | **76-120h** | Mixed team |

---

## Acceptance Criteria (Go/No-Go)

### MVP Light Scenario Release Gate

#### Functional Requirements

- [ ] **FR-001**: System accepts injury severity delta as input (0.2 for light)
- [ ] **FR-001b**: System accepts injury onset month (defaults to current, supports future)
- [ ] **FR-002**: Player PPS adjusted via phi_PPS=0.9 for 1 month
- [ ] **FR-003**: Adjustments revert after 1 month
- [ ] **FR-004**: Team strength recalculated correctly
- [ ] **FR-005**: Win probability decreases proportionally to team strength
- [ ] **FR-006**: Ticket revenue strictly less than baseline
- [ ] **FR-007**: Star-driven revenue unchanged for light injury
- [ ] **FR-008**: Total revenue calculation correct
- [ ] **FR-009**: Optimization re-solved for full horizon T
- [ ] **FR-010**: State transitions at month 1→2 boundary handled correctly

#### Quality Standards

- [ ] **Code Coverage**: ≥80% unit test coverage for light scenario logic
- [ ] **Mathematical Fidelity**: All equations map directly to T5.tex (no approximations)
- [ ] **LaTeX Notation**: All code comments use exact paper notation (verified by code review)
- [ ] **Performance**: E2E light scenario completes in <5 minutes
- [ ] **Documentation**: quickstart.md readable by non-technical stakeholder

#### Testing

- [ ] **Unit Tests**: Light scenario unit tests all pass (T501-T503)
- [ ] **Integration Tests**: test_injury_light.py passes with real Task 1 data (T601)
- [ ] **Edge Cases**: 4 identified edge cases tested or documented (per spec.md Edge Cases)
- [ ] **Regression**: No regressions in existing Task 1 tests

#### Stakeholder Approval

- [ ] **Code Review**: Lead architect sign-off (T801)
- [ ] **Product Review**: Product owner validates Executive Summary output format (T702)
- [ ] **Documentation Review**: Technical writer validates quickstart.md (T703)

---

## Deferred Items & Future Work

### Phase 2 (Moderate & Severe Scenarios)

- Implement moderate injury adjustments (delta=0.5, phi_PPS=0.6, phi_Pot=0.8, 3-month recovery)
- Implement severe injury adjustments (delta=0.8, phi_PPS=0.2, phi_Pot=0.3, 6-month recovery)
- Full test coverage for P2 and P3 scenarios
- Generate `/speckit.tasks` breakdown for Phase 2

### Phase 2+ Enhancements

- Adaptive injury parameter tuning (if future requirements relax fixed-scenario assumption)
- Additional baseline strategies (e.g., rolling average, sensitivity analysis)
- Reporting dashboard integration
- API endpoint exposure (REST/GraphQL)

---

## Execution Instructions

1. **Begin with Phase 1**: Setup project structure (T001-T006)
2. **Execute Phase 2 in parallel**: Start T101-T104 while Phase 1 completes
3. **Sequence Phase 3**: Design → API → Implementation → Testing → Documentation → Review
4. **Phase 4-5**: Create skeletons for moderate/severe deferred to Phase 2
5. **Phase 6**: Polish and document for Phase 2 handoff

**Recommended Start**: T001 (immediately upon feature branch setup)  
**Critical Path Duration**: 4-6 weeks (light scenario MVP)  
**Team Composition**: 1 senior arch (Phase 2), 1-2 mid-level devs (Phase 3), 1 QA/tester (Phase 3-6)

---

**Document Version**: 1.0  
**Last Updated**: 2026-02-02  
**Status**: Ready for Development  
**Next Review**: After Phase 1 completion
