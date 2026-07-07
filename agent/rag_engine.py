from __future__ import annotations
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING
from agent.config import DATA_CONFIDENCE_HIGH_BASELINE_PCT, DATA_CONFIDENCE_HIGH_PARSEABLE_PCT, DATA_CONFIDENCE_LOW_BASELINE_PCT, DATA_CONFIDENCE_LOW_PARSEABLE_PCT, DIMENSION_WEIGHTS, HEALTH_RED, HEALTH_YELLOW, MILESTONE_RED_PENALTY, MILESTONE_SCORE_CAP, MILESTONE_VARIANCE_CAP_DAYS, RAG_AMBER_MIN, RAG_GREEN_MIN, RISK_AT_RISK_PENALTY, RISK_ONHOLD_PENALTY, RISK_RED_THRESHOLD, RISK_VARIANCE_OUTLIER_DAYS, RISK_VARIANCE_PENALTY, SCHEDULE_DEVIATION_CRITICAL, SCHEDULE_DEVIATION_EXCELLENT, STATUS_COMPLETED, STATUS_IN_PROGRESS, STATUS_NOT_STARTED, get_report_date
if TYPE_CHECKING:
    from agent.excel_parser import ProjectData, Task
logger = logging.getLogger(__name__)

@dataclass
class DimensionScore:
    name: str
    score: float
    weight: float
    color: str
    findings: list[str] = field(default_factory=list)

@dataclass
class RAGResult:
    overall_score: float
    rag_color: str
    dimensions: list[DimensionScore]
    data_confidence: str
    data_confidence_details: dict
    critical_issues: list[str]
    report_date: str

def _clamp(value: float, low: float=0.0, high: float=10.0) -> float:
    return max(low, min(high, value))

def get_rag_color(score: float) -> str:
    if score >= RAG_GREEN_MIN:
        return 'Green'
    if score >= RAG_AMBER_MIN:
        return 'Amber'
    return 'Red'

def _active_tasks(tasks: list[Task]) -> list[Task]:
    return [t for t in tasks if not t.is_not_applicable]

def _elapsed_fraction(start: datetime | None, end: datetime | None, today: datetime | None=None) -> float | None:
    if start is None or end is None:
        return None
    today = today or datetime.now()
    total_days = (end - start).days
    if total_days <= 0:
        return None
    elapsed = (today - start).days
    return _clamp(elapsed / total_days, 0.0, 1.0)

def score_schedule_health(project: ProjectData) -> DimensionScore:
    weight = DIMENSION_WEIGHTS['schedule_health']
    findings: list[str] = []
    tasks = _active_tasks(project.tasks)
    expected_pct = _elapsed_fraction(project.summary.start_date, project.summary.end_date)
    actual_pct = project.summary.pct_complete
    if expected_pct is not None:
        deviation = expected_pct - actual_pct
        span = SCHEDULE_DEVIATION_CRITICAL - SCHEDULE_DEVIATION_EXCELLENT
        if span > 0 and deviation > SCHEDULE_DEVIATION_EXCELLENT:
            score = 10.0 * (1.0 - (deviation - SCHEDULE_DEVIATION_EXCELLENT) / span)
        elif deviation <= SCHEDULE_DEVIATION_EXCELLENT:
            score = 10.0
        else:
            score = 0.0
        score = _clamp(score)
        dev_pct = deviation * 100
        act_pct = actual_pct * 100
        exp_pct = expected_pct * 100
        if deviation > 0:
            findings.append(f'Project is {dev_pct:.0f}% behind expected progress ({act_pct:.0f}% actual vs {exp_pct:.0f}% expected)')
        else:
            findings.append(f'Project is on or ahead of schedule ({act_pct:.0f}% actual vs {exp_pct:.0f}% expected)')
    else:
        score = 5.0
        findings.append('Unable to compute schedule deviation (missing project start/end dates)')
    if tasks:
        red_count = sum((1 for t in tasks if t.schedule_health == HEALTH_RED))
        yellow_count = sum((1 for t in tasks if t.schedule_health == HEALTH_YELLOW))
        red_pct = red_count / len(tasks)
        if red_pct > 0.1:
            score = min(score, 5.0)
            findings.append(f'{red_count} of {len(tasks)} tasks ({red_pct:.0%}) have Red schedule health (score capped at 5)')
        elif red_count > 0:
            findings.append(f'{red_count} task(s) have Red schedule health')
        if yellow_count > 0:
            findings.append(f'{yellow_count} task(s) have Yellow schedule health')
    score = _clamp(score)
    return DimensionScore(name='Schedule Health', score=round(score, 2), weight=weight, color=get_rag_color(score), findings=findings)

def score_milestone_health(project: ProjectData) -> DimensionScore:
    weight = DIMENSION_WEIGHTS['milestone_health']
    findings: list[str] = []
    milestones = [t for t in _active_tasks(project.milestones) if t.level == 1]
    today = datetime.now()
    if not milestones:
        return DimensionScore(name='Milestone Health', score=5.0, weight=weight, color='Amber', findings=['No level-1 milestones found in project data'])
    total = len(milestones)
    on_time = 0
    completed_late = 0
    in_progress = 0
    not_started = 0
    overdue = 0
    red_milestones: list[str] = []
    high_variance: list[str] = []
    for m in milestones:
        is_completed = m.status == STATUS_COMPLETED
        is_in_progress = m.status == STATUS_IN_PROGRESS
        is_not_started = m.status == STATUS_NOT_STARTED
        past_end = m.end_date is not None and m.end_date < today
        if is_completed:
            if m.variance_days is not None and m.variance_days < 0:
                completed_late += 1
            else:
                on_time += 1
        elif is_in_progress:
            in_progress += 1
            if past_end:
                overdue += 1
        elif is_not_started:
            not_started += 1
            if past_end:
                overdue += 1
        if m.schedule_health == HEALTH_RED:
            red_milestones.append(m.name)
        if m.variance_days is not None and m.variance_days < -MILESTONE_VARIANCE_CAP_DAYS:
            high_variance.append(m.name)
    score = 10.0 * (on_time / total) if total > 0 else 5.0
    score -= len(red_milestones) * MILESTONE_RED_PENALTY
    if high_variance:
        score = min(score, MILESTONE_SCORE_CAP)
        findings.append(f"{len(high_variance)} milestone(s) with variance > {MILESTONE_VARIANCE_CAP_DAYS} days (score capped at {MILESTONE_SCORE_CAP}): {', '.join(high_variance)}")
    score = _clamp(score)
    findings.append(f'{on_time} of {total} milestones completed on time')
    if completed_late:
        findings.append(f'{completed_late} milestone(s) completed late')
    if overdue:
        findings.append(f'{overdue} of {total} milestones are overdue')
    if in_progress:
        findings.append(f'{in_progress} milestone(s) in progress')
    if not_started:
        findings.append(f'{not_started} milestone(s) not yet started')
    for name in red_milestones:
        findings.append(f'{name} has Red status')
    return DimensionScore(name='Milestone Health', score=round(score, 2), weight=weight, color=get_rag_color(score), findings=findings)

def score_task_velocity(project: ProjectData) -> DimensionScore:
    weight = DIMENSION_WEIGHTS['task_velocity']
    findings: list[str] = []
    tasks = _active_tasks(project.tasks)
    today = datetime.now()
    expected_done: list[Task] = [t for t in tasks if t.end_date is not None and t.end_date <= today]
    actual_done: list[Task] = [t for t in tasks if t.status == STATUS_COMPLETED]
    expected_count = len(expected_done)
    actual_count = len(actual_done)
    if expected_count > 0:
        completion_ratio = actual_count / expected_count
    else:
        completion_ratio = 1.0
    score = 10.0 * min(completion_ratio, 1.0)
    findings.append(f'{actual_count} tasks completed vs {expected_count} expected by today')
    stalled: list[Task] = [t for t in tasks if t.status == STATUS_IN_PROGRESS and t.end_date is not None and (t.end_date < today) and (t.pct_complete < 0.5)]
    if stalled:
        penalty = min(len(stalled) * 0.5, 3.0)
        score -= penalty
        findings.append(f'{len(stalled)} stalled task(s) (In Progress, past due, < 50% complete)')
    overdue_not_started: list[Task] = [t for t in tasks if t.status == STATUS_NOT_STARTED and t.start_date is not None and (t.start_date < today)]
    if overdue_not_started:
        penalty = min(len(overdue_not_started) * 0.3, 3.0)
        score -= penalty
        findings.append(f'{len(overdue_not_started)} task(s) not started despite past start date')
    score = _clamp(score)
    return DimensionScore(name='Task Velocity', score=round(score, 2), weight=weight, color=get_rag_color(score), findings=findings)

def score_risk_blockers(project: ProjectData) -> DimensionScore:
    weight = DIMENSION_WEIGHTS['risk_blockers']
    findings: list[str] = []
    tasks = _active_tasks(project.tasks)
    score = 10.0
    on_hold = [t for t in tasks if t.is_on_hold]
    if on_hold:
        penalty = len(on_hold) * RISK_ONHOLD_PENALTY
        score -= penalty
        findings.append(f'{len(on_hold)} task(s) are On Hold (−{penalty:.0f} points)')
    if tasks:
        red_tasks = [t for t in tasks if t.schedule_health == HEALTH_RED]
        red_pct = len(red_tasks) / len(tasks)
        if red_pct > RISK_RED_THRESHOLD:
            score -= 3.0
            findings.append(f'{len(red_tasks)} of {len(tasks)} tasks ({red_pct:.0%}) have Red status (> {RISK_RED_THRESHOLD:.0%} threshold, −3 points)')
    variance_outliers = [t for t in tasks if t.variance_days is not None and t.variance_days < -RISK_VARIANCE_OUTLIER_DAYS]
    if variance_outliers:
        penalty = len(variance_outliers) * RISK_VARIANCE_PENALTY
        score -= penalty
        findings.append(f'{len(variance_outliers)} task(s) with variance > {RISK_VARIANCE_OUTLIER_DAYS} days behind schedule (−{penalty:.0f} points)')
    if project.summary.at_risk:
        score -= RISK_AT_RISK_PENALTY
        findings.append(f"Project flagged as At Risk: '{project.summary.at_risk}' (−{RISK_AT_RISK_PENALTY:.0f} points)")
    score = _clamp(score)
    if not findings:
        findings.append('No significant risk factors detected')
    return DimensionScore(name='Risk & Blockers', score=round(score, 2), weight=weight, color=get_rag_color(score), findings=findings)

def compute_data_confidence(project: ProjectData) -> tuple[str, dict]:
    dq = project.data_quality or {}
    total_tasks = dq.get('total_tasks', 0)
    total_fields = dq.get('total_fields', 1)
    unparseable_fields = dq.get('unparseable_fields', 0)
    tasks_with_baseline = dq.get('tasks_with_baseline', 0)
    parseable_pct = 1.0 - unparseable_fields / total_fields if total_fields > 0 else 0.0
    baseline_pct = tasks_with_baseline / total_tasks if total_tasks > 0 else 0.0
    details = {'total_tasks': total_tasks, 'total_fields': total_fields, 'unparseable_fields': unparseable_fields, 'parseable_pct': round(parseable_pct, 4), 'tasks_with_baseline': tasks_with_baseline, 'baseline_coverage_pct': round(baseline_pct, 4)}
    if parseable_pct >= DATA_CONFIDENCE_HIGH_PARSEABLE_PCT and baseline_pct >= DATA_CONFIDENCE_HIGH_BASELINE_PCT:
        confidence = 'High'
    elif parseable_pct < DATA_CONFIDENCE_LOW_PARSEABLE_PCT or baseline_pct < DATA_CONFIDENCE_LOW_BASELINE_PCT:
        confidence = 'Low'
    else:
        confidence = 'Medium'
    return (confidence, details)

def compute_rag(project: ProjectData) -> RAGResult:
    dimensions = [score_schedule_health(project), score_milestone_health(project), score_task_velocity(project), score_risk_blockers(project)]
    overall_score = sum((d.score * d.weight for d in dimensions))
    overall_score = round(_clamp(overall_score), 2)
    rag_color = get_rag_color(overall_score)
    data_confidence, data_confidence_details = compute_data_confidence(project)
    critical_keywords = {'red', 'overdue'}
    critical_issues: list[str] = []
    for dim in dimensions:
        if dim.score < 4.0:
            critical_issues.append(f'{dim.name} scored {dim.score}/10 ({dim.color})')
        for finding in dim.findings:
            if any((kw in finding.lower() for kw in critical_keywords)):
                critical_issues.append(finding)
    seen: set[str] = set()
    unique_critical: list[str] = []
    for issue in critical_issues:
        if issue not in seen:
            seen.add(issue)
            unique_critical.append(issue)
    logger.info('RAG evaluation complete: score=%.2f  color=%s  confidence=%s', overall_score, rag_color, data_confidence)
    return RAGResult(overall_score=overall_score, rag_color=rag_color, dimensions=dimensions, data_confidence=data_confidence, data_confidence_details=data_confidence_details, critical_issues=unique_critical, report_date=get_report_date())