# Feature Specification: Task 5 - Player Injury Impact Quantification

**Feature Branch**: `001-task5-injury`  
**Created**: 2026-02-02  
**Status**: Draft  
**Input**: User description: "实现美赛T5" (Implement MCM Task 5: Quantitative Adjustment under Key Player Injury)

## Overview

This specification defines the requirements for implementing Task 5 of the MCM problem: quantitative adjustment of the NYK-ADMS decision engine when a key player is injured. The module evaluates three discrete injury severity scenarios (light, moderate, severe) through deterministic state updates and re-optimization of the existing rolling-horizon problem. No structural changes to the optimization model are introduced; rather, injury effects are incorporated as exogenous state shocks.

## User Scenarios & Testing

### User Story 1 - Assess Light Injury Impact (Priority: P1)

Team management receives notification that a key player has a light injury (delta=0.2) with estimated 1-month recovery. They need to quickly understand how this affects team performance projections and decision recommendations.

**Why this priority**: Light injuries occur frequently in professional sports. Being able to rapidly assess their business impact is essential for operational decision-making and is the most common scenario.

**Independent Test**: Can be fully tested by applying deterministic injury state updates (10% PPS reduction) over 1 month and re-solving optimization. Delivers immediate insight into decision changes under this scenario alone.

**Acceptance Scenarios**:

1. **Given** baseline player PPS and revenue projections, **When** light injury adjustment is applied (phi_PPS=0.9, phi_Pot=1.0 for 1 month), **Then** ticket revenue decreases proportionally to win probability drop while star-driven revenue remains unchanged
2. **Given** updated team strength with injured player, **When** optimization is re-solved, **Then** optimization engine produces adjusted decision vector reflecting new constraints

---

### User Story 2 - Analyze Moderate Injury Scenarios (Priority: P2)

Team management faces a moderate injury scenario (delta=0.5) with 3-month recovery period. They need detailed comparative analysis showing how moderate injury differs from baseline and what strategic pivots are recommended.

**Why this priority**: Moderate injuries represent significant business disruption requiring multi-month recovery. Understanding quantitative impact on revenue and decisions is critical for resource planning.

**Independent Test**: Can be tested by applying deterministic injury state updates (40% PPS reduction, 20% star-revenue reduction for 3 months) and validating that re-optimized decisions reflect this extended impact window.

**Acceptance Scenarios**:

1. **Given** moderate injury parameters (phi_PPS=0.6, phi_Pot=0.8, 3-month recovery), **When** team strength is recalculated, **Then** win probability decreases by deterministic formula per specification
2. **Given** reduced revenue due to both decreased ticket revenue and reduced star-driven revenue, **When** optimization is re-solved, **Then** engine recommends strategic adjustments

---

### User Story 3 - Evaluate Severe Injury Crisis Response (Priority: P3)

Team faces severe injury to star player (delta=0.8) requiring 6-month recovery. Management needs comprehensive impact analysis covering all revenue streams and decision recommendations throughout recovery period.

**Why this priority**: Severe injuries represent existential threats to team performance and revenue. While less frequent, they require most thorough analysis and stress-test system robustness.

**Independent Test**: Can independently validate by applying severe injury adjustments (80% PPS reduction, 70% star-revenue reduction for 6 months) and confirming optimization handles this extreme scenario consistently over extended timeline.

**Acceptance Scenarios**:

1. **Given** severe injury parameters (phi_PPS=0.2, phi_Pot=0.3, 6-month recovery), **When** injury-adjusted team strength is computed, **Then** win probability reflects significant decline over recovery period
2. **Given** compounded revenue loss, **When** optimization is re-solved for 6 consecutive months, **Then** engine produces coherent strategic recommendations that evolve as recovery approaches

---

### Edge Cases

- What happens at injury window boundaries (transition from injury-adjusted to baseline calculations)?
- How does system handle edge case where injured player contribution weight w_i* equals 0?
- How does system behave when injured player's baseline PPS_i*,t is legitimately 0?
- What happens if recovery duration extends beyond optimization horizon T?

## Requirements

### Functional Requirements

- **FR-001**: System MUST accept injury severity parameter delta (0.2, 0.5, or 0.8) as deterministic input
- **FR-002**: System MUST compute injury-adjusted player performance indicators: PPS_i*,t^inj = phi_PPS(delta) * PPS_i*,t and Pot_i*,t^inj = phi_Pot(delta) * Pot_i*,t
- **FR-003**: System MUST apply injury adjustments only for specified recovery duration (1/3/6 months) and revert to baseline afterward
- **FR-004**: System MUST recalculate team strength: TS_t^inj = TS_t - w_i*(1-phi_PPS(delta))*PPS_i*,t
- **FR-005**: System MUST compute injury-adjusted win probability as monotone function: WinProb_t^inj = f_win(TS_t^inj)
- **FR-006**: System MUST apply ticket revenue adjustment: R_t^ticket(delta) = R_t^ticket * (WinProb_t^inj / WinProb_t)
- **FR-007**: System MUST apply star-driven revenue adjustment per hard-coded rule (unchanged for light, (1-delta) multiplier for moderate/severe)
- **FR-008**: System MUST calculate total revenue: R_t^inj = R_t^ticket(delta) + R_t^star(delta) + R_t^baseline
- **FR-009**: System MUST re-solve rolling-horizon optimization producing decision vector x_t*(delta) for each scenario
- **FR-010**: System MUST handle state transitions at injury window boundaries deterministically

### Key Entities

- **Injury Scenario**: Severity (delta), recovery duration, multipliers (phi_PPS, phi_Pot). Three fixed scenarios.
- **Player State**: Performance indicators (PPS, Potential), modified during recovery window, reverting to baseline after
- **Team State**: Weighted aggregation of player contributions, updated based on injury-adjusted states
- **Revenue Stream**: Ticket, star-driven, and baseline components. Ticket scales with win probability; star-driven reduced for moderate/severe
- **Optimization Decision**: Decision vector from re-solved rolling-horizon problem reflecting only deterministic perturbations

## Success Criteria

### Measurable Outcomes

- **SC-001**: Ticket revenue during recovery window is strictly less than baseline (R_t^ticket(delta) < R_t^ticket for all phi_PPS(delta) < 1)
- **SC-002**: Star-driven revenue unchanged for light injury, reduced by (1-delta) for moderate and severe injuries
- **SC-003**: Total revenue calculation produces deterministic output without ambiguity
- **SC-004**: Optimization engine successfully re-solves for all three scenarios producing decision vectors x_t*(0.2), x_t*(0.5), x_t*(0.8)
- **SC-005**: Re-optimized decisions reflect only deterministic state changes, no discretionary overrides
- **SC-006**: Injury adjustments revert to baseline after recovery period expires
- **SC-007**: Edge cases handled consistently without exceptions
- **SC-008**: Comparative analysis quantifies decision differences across injury severity levels

## Assumptions

- Injury applied to exactly one identified core player i* at a time
- All injury parameters are deterministic and fixed per specification
- Win-probability function f_win unchanged; only team strength input varies
- Baseline revenue projections available from Task 1
- Optimization horizon T accommodates all recovery scenarios (minimum 6 months)
- Player performance indicators transition smoothly at recovery boundaries
