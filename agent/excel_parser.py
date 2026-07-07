from __future__ import annotations
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional
import openpyxl
from agent.config import PLAN_B_COLUMNS, S2P_COLUMNS, STATUS_COMPLETED, STATUS_IN_PROGRESS, STATUS_NOT_STARTED, STATUS_ON_HOLD, STATUS_NOT_APPLICABLE, HEALTH_GREEN, HEALTH_YELLOW, HEALTH_RED
logger = logging.getLogger(__name__)
_GARBAGE_VALUES = frozenset({'#UNPARSEABLE', '#REF', '#REF!', '#N/A', '#VALUE!', '#DIV/0!', '#NAME?', '#NULL!', '#NUM!', 'N/A', 'n/a'})
_DURATION_RE = re.compile('^\\s*(-?\\d+)\\s*d?\\s*$', re.IGNORECASE)

@dataclass
class Task:
    name: str
    level: int
    status: Optional[str]
    pct_complete: float
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    baseline_start: Optional[datetime] = None
    baseline_end: Optional[datetime] = None
    variance_days: Optional[int] = None
    schedule_health: Optional[str] = None
    duration_days: Optional[int] = None
    assigned_to: Optional[str] = None
    predecessors: Optional[str] = None
    is_critical: bool = False
    is_on_hold: bool = False
    is_not_applicable: bool = False
    phase_milestone: Optional[str] = None

@dataclass
class ProjectComment:
    row_ref: str
    text: str
    author: Optional[str] = None
    timestamp: Optional[str] = None

@dataclass
class ProjectSummary:
    project_name: str
    project_manager: str
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    pct_complete: float = 0.0
    schedule_health: str = ''
    project_stage: Optional[str] = None
    project_status: str = STATUS_NOT_STARTED
    at_risk: Optional[str] = None
    duration_days: Optional[int] = None

@dataclass
class ProjectData:
    summary: ProjectSummary
    tasks: list[Task] = field(default_factory=list)
    milestones: list[Task] = field(default_factory=list)
    comments: list[ProjectComment] = field(default_factory=list)
    file_name: str = ''
    data_quality: dict = field(default_factory=lambda: {'total_fields': 0, 'unparseable_fields': 0, 'tasks_with_baseline': 0, 'total_tasks': 0})

def clean_value(val) -> object:
    if val is None:
        return None
    if isinstance(val, str) and val.strip().upper() in _GARBAGE_VALUES:
        return None
    return val

def safe_float(val, default: Optional[float]=None) -> Optional[float]:
    val = clean_value(val)
    if val is None:
        return default
    try:
        result = float(val)
        return result
    except (ValueError, TypeError):
        return default

def safe_date(val) -> Optional[datetime]:
    if isinstance(val, datetime):
        return val
    return None

def parse_duration(val) -> Optional[int]:
    val = clean_value(val)
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return int(val)
    val_str = str(val).strip()
    if not val_str:
        return None
    match = _DURATION_RE.match(val_str)
    if match:
        return int(match.group(1))
    return None

def parse_variance(val) -> Optional[int]:
    val = clean_value(val)
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return int(val)
    val_str = str(val).strip()
    if not val_str:
        return None
    match = _DURATION_RE.match(val_str)
    if match:
        return int(match.group(1))
    return None

def _cell(row: tuple, idx: int):
    if idx < 0 or idx >= len(row):
        return None
    return row[idx]

def _str_cell(row: tuple, idx: int) -> Optional[str]:
    val = clean_value(_cell(row, idx))
    if val is None:
        return None
    text = str(val).strip()
    return text if text else None

def _bool_cell(row: tuple, idx: int) -> bool:
    val = clean_value(_cell(row, idx))
    if val is None:
        return False
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val != 0
    text = str(val).strip().lower()
    return text in {'yes', 'true', '1', 'y', 'x'}

def _detect_format(header_row: tuple) -> str:
    if len(header_row) > 5:
        h5 = str(header_row[5]).strip().lower() if header_row[5] else ''
        if 'ancestor' in h5:
            return 'plan_b'
    if len(header_row) > 4:
        h4 = str(header_row[4]).strip().lower() if header_row[4] else ''
        if 'level' in h4:
            return 's2p'
    return 'plan_b'

def _parse_level(val) -> int:
    if val is None:
        return 1
    if isinstance(val, (int, float)):
        return max(int(val), 0)
    val_str = str(val).strip()
    if not val_str:
        return 1
    try:
        return max(int(val_str), 0)
    except ValueError:
        pass
    if '>' in val_str:
        return val_str.count('>') + 1
    if ',' in val_str:
        return val_str.count(',') + 1
    return 1

def _normalise_pct(val) -> float:
    val = clean_value(val)
    if val is None:
        return 0.0
    if isinstance(val, str):
        val = val.strip().rstrip('%')
        try:
            val = float(val)
        except ValueError:
            return 0.0
    try:
        num = float(val)
    except (ValueError, TypeError):
        return 0.0
    if num > 1.0:
        return round(num / 100.0, 4)
    return round(num, 4)

def _determine_status(row: tuple, cols: dict, pct: float) -> Optional[str]:
    raw = _str_cell(row, cols.get('status', -1))
    if _bool_cell(row, cols.get('on_hold', -1)):
        return STATUS_ON_HOLD
    if _bool_cell(row, cols.get('not_applicable', -1)):
        return STATUS_NOT_APPLICABLE
    if raw:
        normalised = raw.strip().title()
        if normalised in {STATUS_COMPLETED, 'Complete', 'Done', 'Finished'}:
            return STATUS_COMPLETED
        if normalised in {STATUS_IN_PROGRESS, 'In-Progress', 'Active', 'Wip'}:
            return STATUS_IN_PROGRESS
        if normalised in {STATUS_NOT_STARTED, 'Not Started', 'Pending', 'Open'}:
            return STATUS_NOT_STARTED
        if normalised in {STATUS_ON_HOLD, 'Hold', 'Paused', 'Blocked'}:
            return STATUS_ON_HOLD
        return raw
    if pct >= 1.0:
        return STATUS_COMPLETED
    if pct > 0.0:
        return STATUS_IN_PROGRESS
    return STATUS_NOT_STARTED

def _parse_task_row(row: tuple, cols: dict, fmt: str, quality: dict) -> Optional[Task]:
    name = _str_cell(row, cols.get('task_name', -1))
    if not name:
        return None
    pct = _normalise_pct(_cell(row, cols.get('pct_complete', -1)))
    if fmt == 'plan_b':
        level = _parse_level(_cell(row, cols.get('ancestors', -1)))
    else:
        level = _parse_level(_cell(row, cols.get('level', -1)))
    start_date = safe_date(clean_value(_cell(row, cols.get('start_date', -1))))
    end_date = safe_date(clean_value(_cell(row, cols.get('end_date', -1))))
    baseline_start = safe_date(clean_value(_cell(row, cols.get('baseline_start', -1))))
    baseline_end = safe_date(clean_value(_cell(row, cols.get('baseline_finish', -1))))
    if fmt == 'plan_b':
        if baseline_start is None:
            baseline_start = safe_date(clean_value(_cell(row, cols.get('baseline_start2', -1))))
        if baseline_end is None:
            baseline_end = safe_date(clean_value(_cell(row, cols.get('baseline_finish2', -1))))
    variance_raw = _cell(row, cols.get('variance', -1))
    variance_days = parse_variance(variance_raw)
    if fmt == 'plan_b' and variance_days is None:
        variance_days = parse_variance(_cell(row, cols.get('variance2', -1)))
    schedule_health = _str_cell(row, cols.get('schedule_health', -1))
    duration_days = parse_duration(_cell(row, cols.get('duration', -1)))
    assigned_to = _str_cell(row, cols.get('assigned_to', -1))
    if assigned_to is None:
        assigned_to = _str_cell(row, cols.get('owner', -1))
    predecessors = _str_cell(row, cols.get('predecessors', -1))
    is_critical = _bool_cell(row, cols.get('critical', -1))
    is_on_hold = _bool_cell(row, cols.get('on_hold', -1))
    is_not_applicable = _bool_cell(row, cols.get('not_applicable', -1))
    phase_milestone = _str_cell(row, cols.get('phase_milestone', -1))
    status = _determine_status(row, cols, pct)
    field_count = 0
    unparseable_count = 0
    for idx in cols.values():
        if idx < 0 or idx >= len(row):
            continue
        field_count += 1
        raw = _cell(row, idx)
        if isinstance(raw, str) and raw.strip().upper() in _GARBAGE_VALUES:
            unparseable_count += 1
    quality['total_fields'] += field_count
    quality['unparseable_fields'] += unparseable_count
    quality['total_tasks'] += 1
    if baseline_start is not None or baseline_end is not None:
        quality['tasks_with_baseline'] += 1
    return Task(name=name, level=level, status=status, pct_complete=pct, start_date=start_date, end_date=end_date, baseline_start=baseline_start, baseline_end=baseline_end, variance_days=variance_days, schedule_health=schedule_health, duration_days=duration_days, assigned_to=assigned_to, predecessors=predecessors, is_critical=is_critical, is_on_hold=is_on_hold, is_not_applicable=is_not_applicable, phase_milestone=phase_milestone)

def _build_summary(first_row: tuple, cols: dict, fmt: str, file_name: str, wb: openpyxl.Workbook=None) -> ProjectSummary:
    task_name_val = _str_cell(first_row, cols.get('task_name', -1))
    if fmt == 's2p':
        project_name = _str_cell(first_row, cols.get('project_name', -1)) or task_name_val or file_name
    else:
        project_name = task_name_val or file_name
    project_manager = _str_cell(first_row, cols.get('project_manager', -1)) or 'Unknown'
    start_date = safe_date(clean_value(_cell(first_row, cols.get('start_date', -1))))
    end_date = safe_date(clean_value(_cell(first_row, cols.get('end_date', -1))))
    pct_complete = _normalise_pct(_cell(first_row, cols.get('pct_complete', -1)))
    schedule_health = _str_cell(first_row, cols.get('schedule_health', -1)) or ''
    phase_milestone = _str_cell(first_row, cols.get('phase_milestone', -1))
    at_risk = _str_cell(first_row, cols.get('at_risk', -1))
    duration_days = parse_duration(_cell(first_row, cols.get('duration', -1)))
    status_raw = _str_cell(first_row, cols.get('status', -1))
    project_status = status_raw if status_raw else 'In Progress'
    project_stage = phase_milestone
    if wb is not None:
        sheet_names_lower = {s.lower(): s for s in wb.sheetnames}
        if 'summary' in sheet_names_lower:
            try:
                ws_summary = wb[sheet_names_lower['summary']]
                summary_rows = list(ws_summary.iter_rows(values_only=True))
                summary_dict = {}
                for row in summary_rows:
                    if row and len(row) >= 2 and row[0]:
                        key = str(row[0]).strip().lower()
                        summary_dict[key] = row[1]
                if 'project manager' in summary_dict and summary_dict['project manager']:
                    project_manager = str(summary_dict['project manager']).strip()
                if 'project stage' in summary_dict and summary_dict['project stage']:
                    project_stage = str(summary_dict['project stage']).strip()
                if 'schedule health' in summary_dict and summary_dict['schedule health']:
                    schedule_health = str(summary_dict['schedule health']).strip()
                if 'at risk' in summary_dict and summary_dict['at risk']:
                    at_risk = str(summary_dict['at risk']).strip()
                if '% complete' in summary_dict:
                    summary_pct = _normalise_pct(summary_dict['% complete'])
                    if summary_pct > 0:
                        pct_complete = summary_pct
                if 'duration' in summary_dict:
                    d = parse_duration(summary_dict['duration'])
                    if d is not None:
                        duration_days = d
            except Exception:
                logger.debug('Could not parse Summary sheet', exc_info=True)
    return ProjectSummary(project_name=project_name, project_manager=project_manager, start_date=start_date, end_date=end_date, pct_complete=pct_complete, schedule_health=schedule_health, project_stage=project_stage, project_status=project_status, at_risk=at_risk, duration_days=duration_days)

def _parse_comments_sheet(wb: openpyxl.Workbook) -> list[ProjectComment]:
    comments: list[ProjectComment] = []
    sheet_names_lower = {s.lower(): s for s in wb.sheetnames}
    comment_sheet_name = None
    for candidate in ('comments', 'comment', 'notes'):
        if candidate in sheet_names_lower:
            comment_sheet_name = sheet_names_lower[candidate]
            break
    if comment_sheet_name is None:
        return comments
    ws = wb[comment_sheet_name]
    rows = list(ws.iter_rows(values_only=True))
    if len(rows) < 2:
        return comments
    for row in rows[1:]:
        if not row or len(row) < 2:
            continue
        row_ref = str(row[0]).strip() if row[0] else ''
        text = str(row[1]).strip() if row[1] else ''
        if not text:
            continue
        author = str(row[2]).strip() if len(row) > 2 and row[2] else None
        timestamp = str(row[3]).strip() if len(row) > 3 and row[3] else None
        comments.append(ProjectComment(row_ref=row_ref, text=text, author=author, timestamp=timestamp))
    return comments

def parse_project_file(filepath: str) -> ProjectData:
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f'Project file not found: {filepath}')
    file_name = path.stem
    try:
        wb = openpyxl.load_workbook(str(path), data_only=True, read_only=True)
    except Exception as exc:
        raise ValueError(f"Failed to open workbook '{filepath}': {exc}") from exc
    ws = wb.active
    if ws is None:
        if not wb.sheetnames:
            raise ValueError(f"Workbook '{filepath}' contains no sheets.")
        ws = wb[wb.sheetnames[0]]
    rows = list(ws.iter_rows(values_only=True))
    if len(rows) < 2:
        raise ValueError(f"Workbook '{filepath}' has no data rows.")
    header_row = rows[0]
    fmt = _detect_format(header_row)
    cols = PLAN_B_COLUMNS if fmt == 'plan_b' else S2P_COLUMNS
    logger.info("Detected format '%s' for file '%s'", fmt, file_name)
    quality: dict = {'total_fields': 0, 'unparseable_fields': 0, 'tasks_with_baseline': 0, 'total_tasks': 0}
    tasks: list[Task] = []
    first_data_row: Optional[tuple] = None
    for row_idx, row in enumerate(rows[1:], start=2):
        if not row or all((c is None for c in row)):
            continue
        if first_data_row is None:
            first_data_row = row
        try:
            task = _parse_task_row(row, cols, fmt, quality)
            if task is not None:
                tasks.append(task)
        except Exception:
            logger.warning("Skipping unparseable row %d in '%s'", row_idx, file_name, exc_info=True)
    if first_data_row is not None:
        summary = _build_summary(first_data_row, cols, fmt, file_name, wb=wb)
    else:
        summary = ProjectSummary(project_name=file_name, project_manager='Unknown')
    milestones = [t for t in tasks if t.level == 1]
    comments = _parse_comments_sheet(wb)
    wb.close()
    return ProjectData(summary=summary, tasks=tasks, milestones=milestones, comments=comments, file_name=file_name, data_quality=quality)