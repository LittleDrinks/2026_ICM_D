# Planning Phase Completion Report: Task 5 - Player Injury Impact Quantification

**Date**: 2026-02-02  
**Branch**: `001-task5-injury`  
**Command**: `/speckit.plan`  
**Status**: ✅ PLANNING COMPLETE - Ready for Phase 0 Research Execution

---

## Executive Summary

Task 5 implementation planning is complete. The module will quantify injury impact on NYK-ADMS decision engine through deterministic state updates and re-optimization across three injury severity scenarios. All constitutional gates passed. Implementation plan specifies integrated Python module (no structural changes to Task 1).

---

## Planning Outputs Generated

### 1. Documentation Artifacts

| Artifact | Location | Purpose | Status |
|----------|----------|---------|--------|
| **spec.md** | `specs/001-task5-injury/spec.md` | Feature specification (3 user stories, 11 FR, 8 SC, 4 edge cases) | ✅ Complete |
| **CLARIFICATION_REPORT.md** | `specs/001-task5-injury/CLARIFICATION_REPORT.md` | Clarification session results (5 key decisions) | ✅ Complete |
| **plan.md** | `specs/001-task5-injury/plan.md` | Implementation plan (technical context, constitution check, project structure, phase breakdown) | ✅ Complete |
| **research.md** | (TBD Phase 0) | Resolution of 4 research questions | → Pending |
| **data-model.md** | (TBD Phase 1a) | Injury scenario model, state transitions, baseline definitions | → Pending |
| **contracts/** | (TBD Phase 1a) | API contracts (player selection, re-solve, output formatting) | → Pending |
| **quickstart.md** | (TBD Phase 1c) | Minimal working example for light injury scenario | → Pending |

### 2. Key Technical Decisions

| Decision | Rationale | Implication |
|----------|-----------|------------|
| **Language**: Python 3.11 in conda mcm environment | Consistency with existing Task 1 codebase and NYK requirements | Deterministic reproducibility across machines |
| **Integration Model**: Bolted-on analysis module (src/scenarios/, src/modules/) | Preserves Task 1 integrity per Constitution Principle I | No changes to core/ or existing engine/ structures |
| **Injury Parameters**: Fixed per T5.tex Table | Three discrete scenarios only (no parameterized injury) | Deterministic, no tuning required |
| **Re-solve Mechanism**: Full remaining horizon T with deterministic transitions | Captures long-term strategy impact | ~5-minute execution window for typical 6-12 month horizon |
| **Output Architecture**: Layered (Executive Summary + Technical Detail) | Supports multi-stakeholder decision-making | Executive summary for management, technical detail for analysts |
| **Baseline Strategy**: Dual baseline (no-injury + current state) | Provides both absolute impact and relative adjustment metrics | More comprehensive analysis than single-baseline approach |

### 3. Constitutional Compliance

| Principle | Status | Notes |
|-----------|--------|-------|
| **I. Paper 1:1 Fidelity** | ✓ PASS | All injury parameters, adjustments, and revenue rules directly from T5.tex |
| **II. Test-Driven Development** | ✓ PASS | 3 scenario streams + 2 baseline comparisons + edge case testing planned |
| **III. Complete Input Specification** | ⚠ CLARIFY | Table 1 completeness TBD in Phase 0 research; likely needs player selection + baseline mode inputs |
| **IV. Environment & Reproducibility** | ✓ PASS | Python 3.11 conda mcm locks all dependencies and environment state |
| **V. Interpretable Output Semantics** | ✓ PASS | Layered output with plain-language executive summary designed |

**Gate Result**: ✅ PASS → Proceed to Phase 0

---

## Phase Breakdown

### Phase 0: Research & Clarification

**Status**: Planned for execution after this plan  
**Duration**: Estimated 2-3 days  
**Research Questions**:

1. **Injury Parameter Validation**
   - Confirm T5.tex Table parameter values (delta, phi_PPS, phi_Pot, recovery_duration)
   - Verify no mathematical ambiguities
   - Identify any missing baseline values

2. **Task 1 Integration Points**
   - Confirm rolling_horizon.py API for state injection and re-solve
   - Verify f_win() (win-probability function) parametrization
   - Identify input data formats (player roster, attributes, baselines)

3. **Baseline Computation Strategy**
   - No-injury baseline computation method
   - Current-state baseline computation method
   - Validation approach using existing test cases

4. **Performance & Scalability**
   - Measure re-solve time for full horizon T with 3 iterations
   - Confirm 5-minute performance goal feasibility
   - Identify optimization bottlenecks if needed

**Output**: research.md (all NEEDS CLARIFICATION items resolved)

### Phase 1: Design & Implementation

**Status**: Planned for execution after Phase 0  
**Duration**: Estimated 2-3 weeks (MVP light scenario focused)

#### Phase 1a: Data Model & Contracts (1 week)

**Deliverables**:
- **data-model.md**: Class hierarchy (InjuryScenario, InjuryAdjustment, BaselineManager, OutputFormatter)
- **API Contracts**: Input schema (player_id, delta, onset_month), output schema (executive_summary, technical_detail, baseline_comparison)

**Design Tasks**:
- [ ] Design InjuryScenario class with 3 fixed parameter sets
- [ ] Design InjuryAdjustment functions: update_pps_injury(), compute_team_strength_adj(), adjust_revenue()
- [ ] Design BaselineManager: compute_no_injury_baseline(), compute_current_state_baseline()
- [ ] Design OutputFormatter: render_executive_summary(), render_technical_detail()

#### Phase 1b: MVP Implementation (1.5 weeks)

**Scope**: Light injury scenario (P1, delta=0.2) fully functional; Moderate/Severe deferred with NotImplementedError

**Implementation Tasks**:
- [ ] Integrate Task 1 rolling_horizon.py API for state injection
- [ ] Implement InjuryScenario with 3 fixed parameter sets
- [ ] Implement deterministic injury adjustments per T5.tex equations
- [ ] Implement dual-baseline computation (no-injury + current-state)
- [ ] Implement light-injury Executive Summary output
- [ ] Write unit tests: test_injury_scenario.py, test_baseline_manager.py, test_output_formatter.py
- [ ] Write integration test: test_injury_light.py (E2E scenario)

#### Phase 1c: Documentation & Quickstart (0.5 week)

**Deliverables**:
- **quickstart.md**: Minimal example showing injury analysis workflow
- Example: "NYK receives notice of light injury to player X (delta=0.2, 1-month recovery)"
- Show command-line invocation and output format

### Phase 2: Full Scenario Coverage (Deferred)

**Status**: Deferred post-MVP  
**Duration**: Estimated 1 week

- Implement moderate injury scenario (delta=0.5, 3-month recovery)
- Implement severe injury scenario (delta=0.8, 6-month recovery)
- Expand testing: test_injury_moderate.py, test_injury_severe.py
- Generate detailed task breakdown via `/speckit.tasks` command

---

## Alignment with Clarification Session

All 5 clarification decisions are incorporated into the plan:

| Clarification | Decision | Implementation Point |
|---------------|----------|----------------------|
| **Q1: Player Selection** | User explicitly selects injured player | Input interface design (Phase 1a API contracts) |
| **Q2: Injury Onset Timing** | Default current month, support future months | Phase 1a: injury_onset_month parameter |
| **Q3: Re-solve Scope** | Full remaining horizon T with transitions | Phase 1b: rolling_horizon.py integration |
| **Q4: Output Format** | Layered (Executive Summary + Technical Detail) | Phase 1b/c: OutputFormatter, quickstart |
| **Q5: Baseline Strategy** | Dual baseline (no-injury + current state) | Phase 0 research + Phase 1a: BaselineManager |

---

## Risk Assessment

| Risk | Mitigation | Priority |
|------|-----------|----------|
| Task 1 rolling_horizon.py API unclear | Phase 0 research confirms API before Phase 1b implementation | HIGH |
| f_win() function impact on injury adjustments | Phase 0 research validates win-probability mapping behavior | HIGH |
| Performance degradation with dual baseline + 3 scenarios | Phase 0 performance profiling; MVP focuses on light scenario only | MEDIUM |
| Input Table 1 completeness | Phase 0 research; deferred inputs marked as Phase 2+ | LOW |

---

## Success Criteria (Go/No-Go for Phase Progression)

### Phase 0 → Phase 1 Gate

- [ ] All 4 research questions resolved (no NEEDS CLARIFICATION items)
- [ ] Task 1 integration API confirmed and available
- [ ] Baseline computation methods validated against existing test cases
- [ ] Performance targets confirmed achievable (<5 minutes for full horizon T)

### Phase 1 → Phase 2 Gate

- [ ] Light injury scenario (MVP) passes all unit and integration tests
- [ ] Dual-baseline comparison produces numerically consistent outputs
- [ ] Executive Summary outputs reviewed by stakeholder (management readability)
- [ ] Code review completed: no T5.tex deviations, LaTeX notation correct, no circular dependencies

---

## Recommended Next Command

```bash
# After plan review and approval:
/speckit.research  # Execute Phase 0 research (if automation available)
# OR manually execute Phase 0 research tasks and generate research.md
```

---

## Appendix: File Locations Summary

| Artifact | Path |
|----------|------|
| Spec | `specs/001-task5-injury/spec.md` |
| Clarification Report | `specs/001-task5-injury/CLARIFICATION_REPORT.md` |
| Implementation Plan | `specs/001-task5-injury/plan.md` |
| Branch | `001-task5-injury` |
| Source Module (Injury) | `src/scenarios/` (TBD) |
| Source Module (Analysis) | `src/modules/` (TBD) |
| Tests | `tests/unit/`, `tests/integration/` (TBD) |

---

**Planning Completion Time**: ~2 hours  
**Artifacts Generated**: 3 documentation files + detailed plan framework  
**Next Action**: Phase 0 research execution  
**Approval Status**: Ready for stakeholder review and Phase 0 start
