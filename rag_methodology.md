# RAG (Red/Amber/Green) Status Methodology
## Project Health Reporting Framework

**Version**: 1.0 | **Date**: July 2026 | **Author**: Project Health Reporting Agent

---

## Purpose

This document defines how the Project Health Reporting Agent determines the RAG (Red/Amber/Green) status for Zycus S2P implementation projects. The methodology is **data-driven**, using signals extracted directly from project plan Excel files, and avoids subjective judgment wherever possible.

---

## Scoring Model

The RAG status is computed as a **weighted composite score** across four dimensions, each scored from 0 (critical) to 10 (excellent):

| # | Dimension | Weight | What It Measures |
|---|---|---|---|
| 1 | **Schedule Health** | 40% | Is the project on track against its planned timeline? |
| 2 | **Milestone Health** | 25% | Are major project phases completing on time? |
| 3 | **Task Completion Velocity** | 20% | Is work being completed at the expected rate? |
| 4 | **Risk & Blockers** | 15% | Are there blocked, on-hold, or at-risk items? |

**Total**: Weighted sum → single score between 0.0 and 10.0.

---

## Dimension Details

### 1. Schedule Health (40%)

**Data Sources**: Start/End dates, Baseline dates, Variance column, % Complete, elapsed time.

| Signal | How Measured |
|---|---|
| **Progress deviation** | Expected % complete (elapsed time ÷ total duration) vs actual % complete. A project at 60% elapsed time but only 44% complete has a -16% deviation. |
| **Baseline variance** | Days behind or ahead of baseline schedule. Negative variance (e.g., "-8d") means behind. |
| **Schedule Health flags** | Count of tasks marked "Red" or "Yellow" in the source data's Schedule Health column. |

**Scoring**: 10 if deviation ≤ 5% → linear decrease → 0 if deviation ≥ 40%.

### 2. Milestone Health (25%)

**Data Sources**: Level 1 (major phase) tasks — their status, % complete, variance, and schedule health.

| Signal | How Measured |
|---|---|
| **Milestone completion rate** | % of milestones that are "Completed" on or before their planned end date. |
| **Red milestones** | Any Level 1 phase with "Red" schedule health or variance > 20 days is flagged as critical. |
| **Overdue milestones** | Milestones with end date in the past but status ≠ "Completed". |

**Scoring**: 10 if all milestones on track → penalized by -2 per Red milestone → capped at 3 if any milestone has > 20d variance.

### 3. Task Completion Velocity (20%)

**Data Sources**: Task status distribution, % Complete values, start/end dates.

| Signal | How Measured |
|---|---|
| **Expected vs actual completion** | How many tasks should be completed by today (based on end dates) vs how many actually are. |
| **Stalled tasks** | "In Progress" tasks with low % complete and end dates in the past = stalled. |
| **Unstarted overdue tasks** | "Not Started" tasks whose start date has already passed. |

**Scoring**: 10 if actual completions ≥ expected → penalized proportionally for shortfalls and stalls.

### 4. Risk & Blockers (15%)

**Data Sources**: On Hold status, At Risk flag, Red/Yellow health counts, variance outliers, comments.

| Signal | How Measured |
|---|---|
| **On Hold tasks** | Each On Hold task = -1 point from base score of 10. |
| **Red health concentration** | % of total tasks with "Red" schedule health. If > 15%, significant penalty. |
| **Variance outliers** | Tasks with variance > 20 days behind = -2 points each. |
| **At Risk flag** | Project-level "At Risk" = additional -3 points. |

**Scoring**: Starts at 10, reduced by each risk signal.

---

## RAG Thresholds

| Composite Score | RAG Status | Meaning |
|---|---|---|
| **7.0 – 10.0** | 🟢 **GREEN** | On track. Minor deviations with clear recovery path. Continue monitoring. |
| **4.0 – 6.9** | 🟡 **AMBER** | At risk. Measurable slippage or emerging issues. PM action required. |
| **0.0 – 3.9** | 🔴 **RED** | Critical. Significant delays, blocked milestones, or systemic issues. Leadership intervention required. |

---

## Data Confidence

Each report includes a **Data Confidence** indicator (High / Medium / Low) as metadata:

| Level | Criteria |
|---|---|
| **High** | > 70% of tasks have baseline dates; < 5% unparseable fields |
| **Medium** | 30–70% baseline coverage; 5–15% unparseable fields |
| **Low** | < 30% baseline coverage or > 15% unparseable fields |

Low confidence means the RAG score may not fully reflect reality. The report clearly states what data is missing.

---

## Assumptions

1. **No budget data**: The source Excel files contain no cost/budget information. Budget burn is excluded from scoring.
2. **Sentiment**: Where a Comments sheet exists, comments are passed to the AI reasoning layer for qualitative context but do not directly affect the numerical score.
3. **Baseline absence**: Tasks without baseline dates are excluded from variance calculations (not penalized, but reduce data confidence).
4. **Hierarchy**: Level 0 = overall project, Level 1 = major phases/milestones, Levels 2+ = sub-tasks.
5. **Today's date**: All calculations use the current system date as the reference point.

---

## Example Application

| Project | Schedule Health | Milestone Health | Velocity | Risk | **Composite** | **RAG** |
|---|---|---|---|---|---|---|
| UniSan S2P (44% complete, 60% elapsed) | 3.0 | 4.0 | 3.5 | 5.0 | **3.6** | 🔴 RED |
| Titan S2P (71% complete, 55% elapsed) | 6.5 | 5.0 | 7.0 | 4.5 | **5.9** | 🟡 AMBER |
