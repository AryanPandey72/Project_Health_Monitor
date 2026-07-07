import os
from datetime import datetime
from io import BytesIO
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from agent.config import MONTHLY_DIR, get_report_date
COLOR_BG_DARK = RGBColor(26, 26, 46)
COLOR_BG_CARD = RGBColor(22, 33, 62)
COLOR_WHITE = RGBColor(255, 255, 255)
COLOR_LIGHT_GRAY = RGBColor(189, 189, 189)
COLOR_GREEN = RGBColor(39, 174, 96)
COLOR_AMBER = RGBColor(243, 156, 18)
COLOR_RED = RGBColor(231, 76, 60)
COLOR_BLUE = RGBColor(52, 152, 219)
COLOR_PURPLE = RGBColor(155, 89, 182)
COLOR_TEAL = RGBColor(26, 188, 156)
RAG_COLORS_MPL = {'Green': '#27AE60', 'Amber': '#F39C12', 'Red': '#E74C3C', 'Yellow': '#F39C12'}

def _get_rag_rgb(color: str) -> RGBColor:
    if color == 'Green':
        return COLOR_GREEN
    elif color in ('Amber', 'Yellow'):
        return COLOR_AMBER
    elif color == 'Red':
        return COLOR_RED
    return COLOR_LIGHT_GRAY

def _set_slide_bg(slide, color=COLOR_BG_DARK):
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = color

def _add_text_box(slide, left, top, width, height, text, font_size=12, color=COLOR_WHITE, bold=False, alignment=PP_ALIGN.LEFT):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    p.font.bold = bold
    p.alignment = alignment
    return txBox

def _add_shape_with_text(slide, left, top, width, height, text, fill_color, font_size=14, font_color=COLOR_WHITE, bold=True):
    from pptx.enum.shapes import MSO_SHAPE
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = font_color
    p.font.bold = bold
    p.alignment = PP_ALIGN.CENTER
    tf.paragraphs[0].space_before = Pt(0)
    tf.paragraphs[0].space_after = Pt(0)
    return shape

def _create_title_slide(prs, report_date):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide)
    _add_text_box(slide, Inches(1), Inches(1.5), Inches(8), Inches(1), 'Monthly Project Health Report', font_size=36, bold=True, alignment=PP_ALIGN.CENTER)
    _add_text_box(slide, Inches(1), Inches(2.5), Inches(8), Inches(0.5), f"{datetime.now().strftime('%B %Y')} | Executive Summary", font_size=18, color=COLOR_LIGHT_GRAY, alignment=PP_ALIGN.CENTER)
    _add_text_box(slide, Inches(1), Inches(3.2), Inches(8), Inches(0.4), f'Report Generated: {report_date}', font_size=12, color=COLOR_LIGHT_GRAY, alignment=PP_ALIGN.CENTER)
    from pptx.enum.shapes import MSO_SHAPE
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(3), Inches(3.0), Inches(4), Pt(3))
    line.fill.solid()
    line.fill.fore_color.rgb = COLOR_BLUE
    line.line.fill.background()
    return slide

def _create_portfolio_slide(prs, all_project_data, all_rag_results):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide)
    _add_text_box(slide, Inches(0.5), Inches(0.3), Inches(9), Inches(0.5), 'Portfolio Overview', font_size=28, bold=True)
    rows = len(all_project_data) + 1
    cols = 6
    table_shape = slide.shapes.add_table(rows, cols, Inches(0.5), Inches(1.2), Inches(9), Inches(0.5 + rows * 0.6))
    table = table_shape.table
    table.columns[0].width = Inches(2.5)
    table.columns[1].width = Inches(1.5)
    table.columns[2].width = Inches(1.2)
    table.columns[3].width = Inches(1.0)
    table.columns[4].width = Inches(1.3)
    table.columns[5].width = Inches(1.5)
    headers = ['Project', 'Project Manager', 'RAG Status', 'Score', '% Complete', 'Stage']
    for col_idx, header in enumerate(headers):
        cell = table.cell(0, col_idx)
        cell.text = header
        for paragraph in cell.text_frame.paragraphs:
            paragraph.font.size = Pt(12)
            paragraph.font.bold = True
            paragraph.font.color.rgb = COLOR_WHITE
            paragraph.alignment = PP_ALIGN.CENTER
        cell.fill.solid()
        cell.fill.fore_color.rgb = COLOR_BG_CARD
    for i, (pd, rr) in enumerate(zip(all_project_data, all_rag_results)):
        row_idx = i + 1
        s = pd.summary
        data = [s.project_name or 'Unknown', s.project_manager or 'Unknown', rr.rag_color.upper(), f'{rr.overall_score:.1f}', f'{s.pct_complete:.0%}', s.project_stage or 'N/A']
        for col_idx, value in enumerate(data):
            cell = table.cell(row_idx, col_idx)
            cell.text = value
            for paragraph in cell.text_frame.paragraphs:
                paragraph.font.size = Pt(11)
                paragraph.font.color.rgb = COLOR_WHITE
                paragraph.alignment = PP_ALIGN.CENTER
            if col_idx == 2:
                cell.fill.solid()
                cell.fill.fore_color.rgb = _get_rag_rgb(rr.rag_color)
                for paragraph in cell.text_frame.paragraphs:
                    paragraph.font.bold = True
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = COLOR_BG_DARK if i % 2 == 0 else COLOR_BG_CARD
    return slide

def _create_trend_chart(all_project_data, all_rag_results) -> BytesIO:
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    fig.patch.set_facecolor('#1A1A2E')
    for ax_idx, (pd, rr) in enumerate(zip(all_project_data, all_rag_results)):
        ax = axes[ax_idx]
        ax.set_facecolor('#16213E')
        dim_names = [d.name.replace('_', ' ').title() for d in rr.dimensions]
        dim_scores = [d.score for d in rr.dimensions]
        dim_colors = [RAG_COLORS_MPL.get(d.color, '#BDC3C7') for d in rr.dimensions]
        bars = ax.barh(dim_names, dim_scores, color=dim_colors, edgecolor='none', height=0.6)
        for bar, score in zip(bars, dim_scores):
            ax.text(bar.get_width() + 0.2, bar.get_y() + bar.get_height() / 2, f'{score:.1f}', va='center', ha='left', color='white', fontsize=9)
        ax.set_xlim(0, 11)
        ax.set_title(pd.summary.project_name or 'Project', color='white', fontsize=11, fontweight='bold', pad=10)
        ax.tick_params(colors='white', labelsize=8)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['bottom'].set_color('#555')
        ax.spines['left'].set_color('#555')
        ax.axvline(x=7, color='#27AE60', linestyle='--', alpha=0.5, linewidth=1)
        ax.axvline(x=4, color='#F39C12', linestyle='--', alpha=0.5, linewidth=1)
    plt.tight_layout(pad=2)
    buf = BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight', facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf

def _create_trend_slide(prs, all_project_data, all_rag_results):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide)
    _add_text_box(slide, Inches(0.5), Inches(0.3), Inches(9), Inches(0.5), 'Health Score Comparison', font_size=28, bold=True)
    chart_buf = _create_trend_chart(all_project_data, all_rag_results)
    slide.shapes.add_picture(chart_buf, Inches(0.3), Inches(1.1), Inches(9.4), Inches(4.2))
    _add_text_box(slide, Inches(0.5), Inches(5.5), Inches(9), Inches(0.3), 'Green dashed line = Green threshold (7.0)  |  Orange dashed line = Amber threshold (4.0)', font_size=10, color=COLOR_LIGHT_GRAY, alignment=PP_ALIGN.CENTER)
    return slide

def _create_risk_heatmap(all_project_data, all_rag_results) -> BytesIO:
    fig, ax = plt.subplots(figsize=(10, 4))
    fig.patch.set_facecolor('#1A1A2E')
    ax.set_facecolor('#16213E')
    categories = ['Schedule\nSlippage', 'Milestone\nOverdue', 'Stalled\nTasks', 'On Hold\nItems', 'Variance\nOutliers']
    bar_width = 0.35
    positions = range(len(categories))
    for idx, (pd, rr) in enumerate(zip(all_project_data, all_rag_results)):
        total = len(pd.tasks) or 1
        red_tasks = sum((1 for t in pd.tasks if t.schedule_health == 'Red'))
        overdue_milestones = sum((1 for m in pd.milestones if m.end_date and m.status != 'Completed' and (m.end_date < datetime.now())))
        stalled = sum((1 for t in pd.tasks if t.status == 'In Progress' and t.end_date and (t.end_date < datetime.now()) and ((t.pct_complete or 0) < 0.5)))
        on_hold = sum((1 for t in pd.tasks if t.is_on_hold))
        variance_outliers = sum((1 for t in pd.tasks if t.variance_days is not None and t.variance_days < -20))
        values = [red_tasks, overdue_milestones, stalled, on_hold, variance_outliers]
        color = '#3498DB' if idx == 0 else '#9B59B6'
        offset = -bar_width / 2 + idx * bar_width
        bars = ax.bar([p + offset for p in positions], values, bar_width, label=pd.summary.project_name or f'Project {idx + 1}', color=color, edgecolor='none', alpha=0.85)
        for bar, val in zip(bars, values):
            if val > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3, str(val), ha='center', va='bottom', color='white', fontsize=9, fontweight='bold')
    ax.set_xticks(positions)
    ax.set_xticklabels(categories, color='white', fontsize=9)
    ax.tick_params(axis='y', colors='white', labelsize=9)
    ax.set_ylabel('Count', color='white', fontsize=10)
    ax.legend(loc='upper right', fontsize=9, facecolor='#16213E', edgecolor='#555', labelcolor='white')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['bottom'].set_color('#555')
    ax.spines['left'].set_color('#555')
    plt.tight_layout()
    buf = BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight', facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf

def _create_risk_slide(prs, all_project_data, all_rag_results, cross_analysis):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide)
    _add_text_box(slide, Inches(0.5), Inches(0.3), Inches(9), Inches(0.5), 'Cross-Project Risk Analysis', font_size=28, bold=True)
    chart_buf = _create_risk_heatmap(all_project_data, all_rag_results)
    slide.shapes.add_picture(chart_buf, Inches(0.3), Inches(1.0), Inches(9.4), Inches(3.5))
    _add_text_box(slide, Inches(0.5), Inches(4.7), Inches(9), Inches(0.3), 'Emerging Risks', font_size=14, bold=True, color=COLOR_AMBER)
    risks = cross_analysis.get('emerging_risks', [])
    risk_text = '\n'.join((f'⚠  {r}' for r in risks[:4]))
    _add_text_box(slide, Inches(0.7), Inches(5.1), Inches(8.5), Inches(1.5), risk_text, font_size=12, color=COLOR_LIGHT_GRAY)
    return slide

def _create_project_deep_dive_slide(prs, project_data, rag_result, ai_analysis):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide)
    summary = project_data.summary
    project_name = summary.project_name or 'Unknown Project'
    _add_text_box(slide, Inches(0.5), Inches(0.2), Inches(7), Inches(0.5), f'Deep Dive: {project_name}', font_size=24, bold=True)
    _add_shape_with_text(slide, Inches(7.5), Inches(0.2), Inches(2), Inches(0.5), f'{rag_result.rag_color.upper()} ({rag_result.overall_score:.1f})', _get_rag_rgb(rag_result.rag_color), font_size=14)
    metrics = [('% Complete', f'{summary.pct_complete:.0%}'), ('Stage', summary.project_stage or 'N/A'), ('PM', summary.project_manager or 'N/A'), ('Confidence', rag_result.data_confidence)]
    for i, (label, value) in enumerate(metrics):
        left = Inches(0.5 + i * 2.3)
        _add_shape_with_text(slide, left, Inches(0.9), Inches(2.0), Inches(0.65), f'{label}\n{value}', COLOR_BG_CARD, font_size=10, bold=False)
    _add_text_box(slide, Inches(0.5), Inches(1.8), Inches(4.5), Inches(0.3), 'Milestone Status', font_size=14, bold=True, color=COLOR_TEAL)
    milestone_text = ''
    for m in project_data.milestones[:8]:
        status_icon = '✓' if m.status == 'Completed' else '▶' if m.status == 'In Progress' else '○'
        health_icon = {'Green': '🟢', 'Yellow': '🟡', 'Red': '🔴'}.get(m.schedule_health or '', '⚪')
        milestone_text += f'{status_icon} {m.name[:40]}  {health_icon}\n'
    _add_text_box(slide, Inches(0.5), Inches(2.1), Inches(4.5), Inches(3.5), milestone_text, font_size=10, color=COLOR_LIGHT_GRAY)
    _add_text_box(slide, Inches(5.2), Inches(1.8), Inches(4.5), Inches(0.3), 'Top Risks', font_size=14, bold=True, color=COLOR_RED)
    risks = ai_analysis.get('key_risks', [])
    risk_text = '\n\n'.join((f'⚠  {r}' for r in risks[:4]))
    _add_text_box(slide, Inches(5.2), Inches(2.2), Inches(4.5), Inches(1.8), risk_text, font_size=11, color=COLOR_LIGHT_GRAY)
    _add_text_box(slide, Inches(5.2), Inches(4.2), Inches(4.5), Inches(0.3), 'Recommendations', font_size=14, bold=True, color=COLOR_GREEN)
    recs = ai_analysis.get('recommendations', [])
    rec_text = '\n\n'.join((f'→  {r}' for r in recs[:3]))
    _add_text_box(slide, Inches(5.2), Inches(4.6), Inches(4.5), Inches(1.5), rec_text, font_size=11, color=COLOR_LIGHT_GRAY)
    return slide

def _create_recommendations_slide(prs, cross_analysis):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide)
    _add_text_box(slide, Inches(0.5), Inches(0.3), Inches(9), Inches(0.5), 'Recommendations & Next Steps', font_size=28, bold=True)
    _add_text_box(slide, Inches(0.5), Inches(1.0), Inches(9), Inches(0.3), 'Portfolio Summary', font_size=16, bold=True, color=COLOR_BLUE)
    _add_text_box(slide, Inches(0.7), Inches(1.4), Inches(8.5), Inches(1.0), cross_analysis.get('portfolio_summary', 'N/A'), font_size=13, color=COLOR_LIGHT_GRAY)
    _add_text_box(slide, Inches(0.5), Inches(2.5), Inches(9), Inches(0.3), 'Executive Recommendations', font_size=16, bold=True, color=COLOR_GREEN)
    recs = cross_analysis.get('executive_recommendations', [])
    for i, rec in enumerate(recs[:4]):
        _add_shape_with_text(slide, Inches(0.7), Inches(3.0 + i * 0.6), Inches(8.5), Inches(0.45), f'  {i + 1}.  {rec}', COLOR_BG_CARD, font_size=12, font_color=COLOR_WHITE, bold=False)
    _add_text_box(slide, Inches(0.5), Inches(5.5), Inches(9), Inches(0.3), 'Resource Observations', font_size=14, bold=True, color=COLOR_PURPLE)
    _add_text_box(slide, Inches(0.7), Inches(5.9), Inches(8.5), Inches(0.5), cross_analysis.get('resource_observations', 'N/A'), font_size=12, color=COLOR_LIGHT_GRAY)
    return slide

def generate_monthly_presentation(all_project_data, all_rag_results, all_ai_analyses, cross_analysis, output_dir=None):
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)
    report_date = get_report_date()
    _create_title_slide(prs, report_date)
    _create_portfolio_slide(prs, all_project_data, all_rag_results)
    _create_trend_slide(prs, all_project_data, all_rag_results)
    _create_risk_slide(prs, all_project_data, all_rag_results, cross_analysis)
    for pd, rr, ai in zip(all_project_data, all_rag_results, all_ai_analyses):
        _create_project_deep_dive_slide(prs, pd, rr, ai)
    _create_recommendations_slide(prs, cross_analysis)
    out_dir = output_dir or MONTHLY_DIR
    os.makedirs(out_dir, exist_ok=True)
    filename = f"Monthly_Health_Report_{datetime.now().strftime('%Y-%m')}.pptx"
    filepath = os.path.join(out_dir, filename)
    prs.save(filepath)
    print(f'  [Presentation] Monthly report saved to: {filepath}')
    return filepath