import os
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, numbers
from openpyxl.utils import get_column_letter
from agent.config import WEEKLY_DIR, get_report_date, get_report_week, STATUS_COMPLETED, STATUS_IN_PROGRESS, STATUS_NOT_STARTED, STATUS_ON_HOLD, HEALTH_GREEN, HEALTH_YELLOW, HEALTH_RED
FILL_GREEN = PatternFill(start_color='27AE60', end_color='27AE60', fill_type='solid')
FILL_AMBER = PatternFill(start_color='F39C12', end_color='F39C12', fill_type='solid')
FILL_RED = PatternFill(start_color='E74C3C', end_color='E74C3C', fill_type='solid')
FILL_HEADER = PatternFill(start_color='2C3E50', end_color='2C3E50', fill_type='solid')
FILL_LIGHT_GRAY = PatternFill(start_color='F8F9FA', end_color='F8F9FA', fill_type='solid')
FILL_WHITE = PatternFill(start_color='FFFFFF', end_color='FFFFFF', fill_type='solid')
FILL_DARK_BG = PatternFill(start_color='1A1A2E', end_color='1A1A2E', fill_type='solid')
FILL_CARD_BG = PatternFill(start_color='16213E', end_color='16213E', fill_type='solid')
FONT_HEADER = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
FONT_TITLE = Font(name='Calibri', size=16, bold=True, color='2C3E50')
FONT_SUBTITLE = Font(name='Calibri', size=12, bold=True, color='2C3E50')
FONT_BODY = Font(name='Calibri', size=10, color='333333')
FONT_BODY_BOLD = Font(name='Calibri', size=10, bold=True, color='333333')
FONT_RAG_LARGE = Font(name='Calibri', size=20, bold=True, color='FFFFFF')
FONT_SCORE = Font(name='Calibri', size=14, bold=True, color='2C3E50')
FONT_WHITE = Font(name='Calibri', size=10, bold=True, color='FFFFFF')
ALIGN_CENTER = Alignment(horizontal='center', vertical='center', wrap_text=True)
ALIGN_LEFT = Alignment(horizontal='left', vertical='center', wrap_text=True)
ALIGN_LEFT_TOP = Alignment(horizontal='left', vertical='top', wrap_text=True)
THIN_BORDER = Border(left=Side(style='thin', color='DEE2E6'), right=Side(style='thin', color='DEE2E6'), top=Side(style='thin', color='DEE2E6'), bottom=Side(style='thin', color='DEE2E6'))

def _get_rag_fill(color: str) -> PatternFill:
    if color == 'Green' or color == 'green':
        return FILL_GREEN
    elif color == 'Amber' or color == 'amber' or color == 'Yellow':
        return FILL_AMBER
    elif color == 'Red' or color == 'red':
        return FILL_RED
    return FILL_LIGHT_GRAY

def _apply_header_row(ws, row, headers, col_widths=None):
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_idx, value=header)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = ALIGN_CENTER
        cell.border = THIN_BORDER
    if col_widths:
        for col_idx, width in enumerate(col_widths, 1):
            ws.column_dimensions[get_column_letter(col_idx)].width = width

def _apply_data_cell(ws, row, col, value, font=None, fill=None, align=None, number_format=None):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font = font or FONT_BODY
    cell.fill = fill or FILL_WHITE
    cell.alignment = align or ALIGN_LEFT
    cell.border = THIN_BORDER
    if number_format:
        cell.number_format = number_format
    return cell

def _create_executive_summary_sheet(wb, project_data, rag_result, ai_analysis):
    ws = wb.active
    ws.title = 'Executive Summary'
    ws.sheet_properties.tabColor = '2C3E50'
    summary = project_data.summary
    report_date = get_report_date()
    ws.column_dimensions['A'].width = 25
    ws.column_dimensions['B'].width = 55
    ws.column_dimensions['C'].width = 20
    ws.column_dimensions['D'].width = 20
    ws.merge_cells('A1:D1')
    title_cell = ws.cell(row=1, column=1, value='Weekly Project Health Report')
    title_cell.font = FONT_TITLE
    title_cell.alignment = ALIGN_CENTER
    title_cell.fill = FILL_LIGHT_GRAY
    ws.merge_cells('A2:D2')
    date_cell = ws.cell(row=2, column=1, value=f'Report Date: {report_date} | Week: {get_report_week()}')
    date_cell.font = FONT_BODY
    date_cell.alignment = ALIGN_CENTER
    ws.merge_cells('A4:D4')
    rag_cell = ws.cell(row=4, column=1, value=f'  Overall Status: {rag_result.rag_color.upper()}  |  Score: {rag_result.overall_score:.1f} / 10')
    rag_cell.font = FONT_RAG_LARGE
    rag_cell.fill = _get_rag_fill(rag_result.rag_color)
    rag_cell.alignment = ALIGN_CENTER
    ws.row_dimensions[4].height = 45
    row = 6
    _apply_header_row(ws, row, ['Field', 'Value', '', ''], [25, 55, 20, 20])
    details = [('Project Name', summary.project_name or 'Unknown'), ('Project Manager', summary.project_manager or 'Unknown'), ('Project Stage', summary.project_stage or 'Unknown'), ('Timeline', f"{(summary.start_date.strftime('%b %d, %Y') if summary.start_date else 'N/A')} — {(summary.end_date.strftime('%b %d, %Y') if summary.end_date else 'N/A')}"), ('Duration', f"{summary.duration_days or 'N/A'} days"), ('% Complete', f'{summary.pct_complete:.0%}'), ('Data Confidence', rag_result.data_confidence)]
    for i, (field, value) in enumerate(details):
        r = row + 1 + i
        _apply_data_cell(ws, r, 1, field, font=FONT_BODY_BOLD)
        _apply_data_cell(ws, r, 2, value)
        bg = FILL_LIGHT_GRAY if i % 2 == 0 else FILL_WHITE
        ws.cell(row=r, column=1).fill = bg
        ws.cell(row=r, column=2).fill = bg
    row = row + len(details) + 2
    ws.merge_cells(f'A{row}:D{row}')
    section_cell = ws.cell(row=row, column=1, value='Executive Summary')
    section_cell.font = FONT_SUBTITLE
    section_cell.fill = FILL_LIGHT_GRAY
    row += 1
    ws.merge_cells(f'A{row}:D{row}')
    summary_cell = ws.cell(row=row, column=1, value=ai_analysis.get('executive_summary', 'N/A'))
    summary_cell.font = FONT_BODY
    summary_cell.alignment = ALIGN_LEFT_TOP
    ws.row_dimensions[row].height = 80
    row += 2
    ws.merge_cells(f'A{row}:D{row}')
    ws.cell(row=row, column=1, value='Key Risks').font = FONT_SUBTITLE
    ws.cell(row=row, column=1).fill = FILL_LIGHT_GRAY
    for risk in ai_analysis.get('key_risks', []):
        row += 1
        ws.merge_cells(f'A{row}:D{row}')
        ws.cell(row=row, column=1, value=f'  ⚠  {risk}').font = FONT_BODY
        ws.cell(row=row, column=1).alignment = ALIGN_LEFT_TOP
    row += 2
    ws.merge_cells(f'A{row}:D{row}')
    ws.cell(row=row, column=1, value='Recommendations').font = FONT_SUBTITLE
    ws.cell(row=row, column=1).fill = FILL_LIGHT_GRAY
    for rec in ai_analysis.get('recommendations', []):
        row += 1
        ws.merge_cells(f'A{row}:D{row}')
        ws.cell(row=row, column=1, value=f'  ✓  {rec}').font = FONT_BODY
        ws.cell(row=row, column=1).alignment = ALIGN_LEFT_TOP
    row += 2
    ws.merge_cells(f'A{row}:D{row}')
    ws.cell(row=row, column=1, value='Outlook (Next 2-4 Weeks)').font = FONT_SUBTITLE
    ws.cell(row=row, column=1).fill = FILL_LIGHT_GRAY
    row += 1
    ws.merge_cells(f'A{row}:D{row}')
    ws.cell(row=row, column=1, value=ai_analysis.get('outlook', 'N/A')).font = FONT_BODY
    ws.cell(row=row, column=1).alignment = ALIGN_LEFT_TOP
    return ws

def _create_dimension_sheet(wb, rag_result):
    ws = wb.create_sheet('Dimension Breakdown')
    ws.sheet_properties.tabColor = '3498DB'
    ws.merge_cells('A1:E1')
    ws.cell(row=1, column=1, value='RAG Scoring — Dimension Breakdown').font = FONT_TITLE
    ws.cell(row=1, column=1).alignment = ALIGN_CENTER
    headers = ['Dimension', 'Score', 'Weight', 'Status', 'Key Findings']
    widths = [25, 12, 12, 12, 65]
    _apply_header_row(ws, 3, headers, widths)
    for i, dim in enumerate(rag_result.dimensions):
        row = 4 + i
        _apply_data_cell(ws, row, 1, dim.name, font=FONT_BODY_BOLD)
        _apply_data_cell(ws, row, 2, f'{dim.score:.1f} / 10', align=ALIGN_CENTER)
        _apply_data_cell(ws, row, 3, f'{dim.weight:.0%}', align=ALIGN_CENTER)
        status_cell = _apply_data_cell(ws, row, 4, dim.color, font=FONT_WHITE, align=ALIGN_CENTER)
        status_cell.fill = _get_rag_fill(dim.color)
        findings_text = '\n'.join((f'• {f}' for f in dim.findings)) if dim.findings else 'No findings'
        _apply_data_cell(ws, row, 5, findings_text, align=ALIGN_LEFT_TOP)
        ws.row_dimensions[row].height = max(30, len(dim.findings) * 18)
    row = 4 + len(rag_result.dimensions) + 1
    ws.merge_cells(f'A{row}:C{row}')
    _apply_data_cell(ws, row, 1, 'OVERALL SCORE', font=FONT_BODY_BOLD)
    _apply_data_cell(ws, row, 4, f'{rag_result.overall_score:.1f} / 10', font=FONT_SCORE, align=ALIGN_CENTER)
    overall_cell = ws.cell(row=row, column=4)
    overall_cell.fill = _get_rag_fill(rag_result.rag_color)
    overall_cell.font = FONT_WHITE
    return ws

def _create_milestone_sheet(wb, project_data, rag_result):
    ws = wb.create_sheet('Milestone Status')
    ws.sheet_properties.tabColor = '9B59B6'
    ws.merge_cells('A1:H1')
    ws.cell(row=1, column=1, value='Milestone Status — Level 1 Phases').font = FONT_TITLE
    ws.cell(row=1, column=1).alignment = ALIGN_CENTER
    headers = ['Milestone', 'Status', '% Complete', 'Start Date', 'End Date', 'Variance', 'Health', 'Notes']
    widths = [40, 15, 12, 15, 15, 12, 12, 30]
    _apply_header_row(ws, 3, headers, widths)
    for i, m in enumerate(project_data.milestones):
        row = 4 + i
        bg = FILL_LIGHT_GRAY if i % 2 == 0 else FILL_WHITE
        _apply_data_cell(ws, row, 1, m.name, font=FONT_BODY_BOLD, fill=bg)
        _apply_data_cell(ws, row, 2, m.status or 'Unknown', fill=bg, align=ALIGN_CENTER)
        pct_cell = _apply_data_cell(ws, row, 3, m.pct_complete if m.pct_complete is not None else 0, fill=bg, align=ALIGN_CENTER)
        pct_cell.number_format = '0%'
        start_str = m.start_date.strftime('%Y-%m-%d') if m.start_date else 'N/A'
        end_str = m.end_date.strftime('%Y-%m-%d') if m.end_date else 'N/A'
        _apply_data_cell(ws, row, 4, start_str, fill=bg, align=ALIGN_CENTER)
        _apply_data_cell(ws, row, 5, end_str, fill=bg, align=ALIGN_CENTER)
        var_str = f'{m.variance_days}d' if m.variance_days is not None else 'N/A'
        _apply_data_cell(ws, row, 6, var_str, fill=bg, align=ALIGN_CENTER)
        health = m.schedule_health or 'N/A'
        health_cell = _apply_data_cell(ws, row, 7, health, font=FONT_WHITE, align=ALIGN_CENTER)
        if health in ('Green', 'Yellow', 'Red'):
            health_cell.fill = _get_rag_fill(health)
        else:
            health_cell.fill = bg
            health_cell.font = FONT_BODY
        notes = ''
        if m.end_date and m.status != STATUS_COMPLETED and (m.end_date < datetime.now()):
            notes = '⚠ OVERDUE'
        if m.is_on_hold:
            notes += ' | ON HOLD'
        _apply_data_cell(ws, row, 8, notes, fill=bg)
    return ws

def _create_risk_register_sheet(wb, project_data):
    ws = wb.create_sheet('Risk Register')
    ws.sheet_properties.tabColor = 'E74C3C'
    ws.merge_cells('A1:G1')
    ws.cell(row=1, column=1, value='Risk Register — At-Risk Tasks').font = FONT_TITLE
    ws.cell(row=1, column=1).alignment = ALIGN_CENTER
    risk_tasks = [t for t in project_data.tasks if t.schedule_health in (HEALTH_RED, HEALTH_YELLOW) or t.is_on_hold or (t.variance_days is not None and t.variance_days < -15)]

    def sort_key(t):
        health_order = {HEALTH_RED: 0, HEALTH_YELLOW: 1, HEALTH_GREEN: 2}
        return (health_order.get(t.schedule_health, 3), t.variance_days or 0)
    risk_tasks.sort(key=sort_key)
    headers = ['Task Name', 'Status', 'Health', '% Complete', 'End Date', 'Variance', 'Assigned To']
    widths = [45, 15, 12, 12, 15, 12, 25]
    _apply_header_row(ws, 3, headers, widths)
    if not risk_tasks:
        ws.merge_cells('A4:G4')
        ws.cell(row=4, column=1, value='No at-risk tasks identified.').font = FONT_BODY
        return ws
    for i, t in enumerate(risk_tasks[:50]):
        row = 4 + i
        bg = FILL_LIGHT_GRAY if i % 2 == 0 else FILL_WHITE
        _apply_data_cell(ws, row, 1, t.name, fill=bg)
        _apply_data_cell(ws, row, 2, t.status or 'Unknown', fill=bg, align=ALIGN_CENTER)
        health_cell = _apply_data_cell(ws, row, 3, t.schedule_health or 'N/A', font=FONT_WHITE, align=ALIGN_CENTER)
        if t.schedule_health in ('Green', 'Yellow', 'Red'):
            health_cell.fill = _get_rag_fill(t.schedule_health)
        else:
            health_cell.fill = bg
            health_cell.font = FONT_BODY
        pct_cell = _apply_data_cell(ws, row, 4, t.pct_complete if t.pct_complete is not None else 0, fill=bg, align=ALIGN_CENTER)
        pct_cell.number_format = '0%'
        end_str = t.end_date.strftime('%Y-%m-%d') if t.end_date else 'N/A'
        _apply_data_cell(ws, row, 5, end_str, fill=bg, align=ALIGN_CENTER)
        var_str = f'{t.variance_days}d' if t.variance_days is not None else 'N/A'
        _apply_data_cell(ws, row, 6, var_str, fill=bg, align=ALIGN_CENTER)
        _apply_data_cell(ws, row, 7, t.assigned_to or 'Unassigned', fill=bg)
    row = 4 + min(len(risk_tasks), 50) + 1
    ws.merge_cells(f'A{row}:G{row}')
    ws.cell(row=row, column=1, value=f'Total at-risk tasks: {len(risk_tasks)}').font = FONT_BODY_BOLD
    return ws

def _create_data_quality_sheet(wb, project_data, rag_result):
    ws = wb.create_sheet('Data Quality')
    ws.sheet_properties.tabColor = '1ABC9C'
    ws.merge_cells('A1:C1')
    ws.cell(row=1, column=1, value='Data Quality Assessment').font = FONT_TITLE
    ws.cell(row=1, column=1).alignment = ALIGN_CENTER
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 50
    _apply_header_row(ws, 3, ['Metric', 'Value', 'Notes'], [30, 20, 50])
    dq = project_data.data_quality
    total = dq.get('total_tasks', 0)
    baseline_count = dq.get('tasks_with_baseline', 0)
    unparseable = dq.get('unparseable_fields', 0)
    total_fields = dq.get('total_fields', 1)
    metrics = [('Data Confidence Level', rag_result.data_confidence, 'Overall confidence in the data quality'), ('Total Tasks', str(total), 'Number of task rows in the project plan'), ('Tasks with Baseline Dates', f'{baseline_count} / {total} ({baseline_count / total:.0%})' if total > 0 else 'N/A', 'Tasks with baseline start/end dates for variance calculation'), ('Unparseable Fields', f'{unparseable} / {total_fields} ({unparseable / total_fields:.1%})' if total_fields > 0 else 'N/A', 'Fields containing #UNPARSEABLE, #REF, or other invalid data'), ('Parseable Data Rate', f'{1 - unparseable / total_fields:.1%}' if total_fields > 0 else 'N/A', 'Percentage of fields with valid, usable data')]
    for i, (metric, value, notes) in enumerate(metrics):
        row = 4 + i
        bg = FILL_LIGHT_GRAY if i % 2 == 0 else FILL_WHITE
        _apply_data_cell(ws, row, 1, metric, font=FONT_BODY_BOLD, fill=bg)
        _apply_data_cell(ws, row, 2, value, fill=bg, align=ALIGN_CENTER)
        _apply_data_cell(ws, row, 3, notes, fill=bg)
    row = 4 + len(metrics) + 1
    ws.merge_cells(f'A{row}:C{row}')
    ws.cell(row=row, column=1, value='Caveats & Limitations').font = FONT_SUBTITLE
    ws.cell(row=row, column=1).fill = FILL_LIGHT_GRAY
    caveats = ['No budget/cost data is available in the source files. Budget burn is not assessed.', 'Tasks without baseline dates are excluded from variance calculations.', 'Fields marked #UNPARSEABLE or #REF are treated as missing data (not errors).', 'The RAG score reflects available data only. Low confidence means the true status may differ.']
    for caveat in caveats:
        row += 1
        ws.merge_cells(f'A{row}:C{row}')
        ws.cell(row=row, column=1, value=f'  •  {caveat}').font = FONT_BODY
        ws.cell(row=row, column=1).alignment = ALIGN_LEFT_TOP
    return ws

def generate_weekly_report(project_data, rag_result, ai_analysis, output_dir=None):
    wb = Workbook()
    _create_executive_summary_sheet(wb, project_data, rag_result, ai_analysis)
    _create_dimension_sheet(wb, rag_result)
    _create_milestone_sheet(wb, project_data, rag_result)
    _create_risk_register_sheet(wb, project_data)
    _create_data_quality_sheet(wb, project_data, rag_result)
    out_dir = output_dir or WEEKLY_DIR
    os.makedirs(out_dir, exist_ok=True)
    project_name = (project_data.summary.project_name or 'project').replace(' ', '_').replace('/', '-')
    if len(project_name) > 40:
        project_name = project_name[:40]
    filename = f'{project_name}_{get_report_week()}_{get_report_date()}.xlsx'
    filepath = os.path.join(out_dir, filename)
    wb.save(filepath)
    print(f'  [Report] Weekly report saved to: {filepath}')
    return filepath