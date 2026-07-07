import sys
import os
import glob
from datetime import datetime
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

def _print_banner():
    print()
    print('=' * 65)
    print('  📊  Project Health Reporting Agent  v1.0')
    print('  ─────────────────────────────────────')
    print(f"  Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}  |  Week: ", end='')
    from agent.config import get_report_week
    print(get_report_week())
    print('=' * 65)
    print()

def _run_analysis(filepath: str):
    from agent.excel_parser import parse_project_file
    from agent.rag_engine import compute_rag
    from agent.ai_reasoner import generate_ai_analysis
    print(f'  [1/3] Parsing project file: {os.path.basename(filepath)}')
    project_data = parse_project_file(filepath)
    print(f"        → Project: {project_data.summary.project_name or 'Unknown'}")
    print(f'        → Tasks: {len(project_data.tasks)} | Milestones: {len(project_data.milestones)}')
    print(f'        → Data quality: {project_data.data_quality}')
    print(f'  [2/3] Computing RAG status...')
    rag_result = compute_rag(project_data)
    print(f'        → RAG: {rag_result.rag_color} (Score: {rag_result.overall_score:.1f}/10)')
    print(f'        → Data Confidence: {rag_result.data_confidence}')
    for dim in rag_result.dimensions:
        color_icon = {'Green': '🟢', 'Amber': '🟡', 'Red': '🔴'}.get(dim.color, '⚪')
        print(f'        → {dim.name}: {dim.score:.1f}/10 {color_icon}')
    print(f'  [3/3] Generating AI analysis...')
    ai_analysis = generate_ai_analysis(project_data, rag_result)
    print(f'        → Executive summary generated')
    return (project_data, rag_result, ai_analysis)

def cmd_analyze(filepath: str):
    _print_banner()
    print(f'  Mode: ANALYZE (console output only)')
    print(f'  File: {filepath}')
    print()
    project_data, rag_result, ai_analysis = _run_analysis(filepath)
    print()
    print('─' * 65)
    rag_icon = {'Green': '🟢', 'Amber': '🟡', 'Red': '🔴'}.get(rag_result.rag_color, '⚪')
    print(f'  {rag_icon}  OVERALL STATUS: {rag_result.rag_color.upper()} (Score: {rag_result.overall_score:.1f}/10)')
    print('─' * 65)
    print(f'\n  Executive Summary:')
    print(f"  {ai_analysis.get('executive_summary', 'N/A')}")
    print(f'\n  Key Risks:')
    for risk in ai_analysis.get('key_risks', []):
        print(f'    ⚠  {risk}')
    print(f'\n  Recommendations:')
    for rec in ai_analysis.get('recommendations', []):
        print(f'    ✓  {rec}')
    print(f"\n  Outlook: {ai_analysis.get('outlook', 'N/A')}")
    if rag_result.critical_issues:
        print(f'\n  Critical Issues:')
        for issue in rag_result.critical_issues[:5]:
            print(f'    ❗ {issue}')
    print()

def cmd_weekly(filepath: str):
    _print_banner()
    print(f'  Mode: WEEKLY REPORT')
    print(f'  File: {filepath}')
    print()
    project_data, rag_result, ai_analysis = _run_analysis(filepath)
    from agent.report_generator import generate_weekly_report
    report_path = generate_weekly_report(project_data, rag_result, ai_analysis)
    print()
    print(f'  ✅  Weekly report generated: {report_path}')
    print()

def cmd_weekly_all():
    _print_banner()
    print(f'  Mode: WEEKLY REPORT (ALL FILES)')
    print()
    xlsx_files = glob.glob('*.xlsx')
    xlsx_files = [f for f in xlsx_files if not f.startswith('outputs')]
    if not xlsx_files:
        print('  ❌  No .xlsx files found in current directory.')
        return
    print(f'  Found {len(xlsx_files)} project file(s):')
    for f in xlsx_files:
        print(f'    → {f}')
    print()
    for filepath in xlsx_files:
        print(f"{'─' * 65}")
        print(f'  Processing: {filepath}')
        print(f"{'─' * 65}")
        try:
            project_data, rag_result, ai_analysis = _run_analysis(filepath)
            from agent.report_generator import generate_weekly_report
            report_path = generate_weekly_report(project_data, rag_result, ai_analysis)
            print(f'  ✅  Report saved: {report_path}')
        except Exception as e:
            print(f'  ❌  Error processing {filepath}: {e}')
        print()
    print(f'  ✅  All weekly reports generated.')
    print()

def cmd_monthly():
    _print_banner()
    print(f'  Mode: MONTHLY EXECUTIVE PRESENTATION')
    print()
    xlsx_files = glob.glob('*.xlsx')
    xlsx_files = [f for f in xlsx_files if not f.startswith('outputs')]
    if not xlsx_files:
        print('  ❌  No .xlsx files found in current directory.')
        return
    print(f'  Found {len(xlsx_files)} project file(s)')
    print()
    all_project_data = []
    all_rag_results = []
    all_ai_analyses = []
    for filepath in xlsx_files:
        print(f"{'─' * 65}")
        print(f'  Analyzing: {filepath}')
        print(f"{'─' * 65}")
        try:
            project_data, rag_result, ai_analysis = _run_analysis(filepath)
            all_project_data.append(project_data)
            all_rag_results.append(rag_result)
            all_ai_analyses.append(ai_analysis)
        except Exception as e:
            print(f'  ❌  Error processing {filepath}: {e}')
        print()
    if not all_project_data:
        print('  ❌  No projects were successfully analyzed.')
        return
    print(f"{'─' * 65}")
    print(f'  Generating cross-project analysis...')
    print(f"{'─' * 65}")
    from agent.ai_reasoner import generate_cross_project_analysis
    cross_analysis = generate_cross_project_analysis(all_project_data, all_rag_results)
    print(f'  ✅  Cross-project analysis complete')
    print(f'\n  Generating PPTX presentation...')
    from agent.presentation import generate_monthly_presentation
    pptx_path = generate_monthly_presentation(all_project_data, all_rag_results, all_ai_analyses, cross_analysis)
    print(f'\n  Also generating individual weekly reports...')
    from agent.report_generator import generate_weekly_report
    for pd, rr, ai in zip(all_project_data, all_rag_results, all_ai_analyses):
        generate_weekly_report(pd, rr, ai)
    print()
    print(f'  ✅  Monthly presentation saved: {pptx_path}')
    print(f'  ✅  Individual weekly reports also generated in outputs/weekly/')
    print()

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    command = sys.argv[1].lower()
    if command == 'analyze':
        if len(sys.argv) < 3:
            print('  Usage: python -m agent.main analyze <file.xlsx>')
            sys.exit(1)
        cmd_analyze(sys.argv[2])
    elif command == 'weekly':
        if len(sys.argv) < 3:
            print('  Usage: python -m agent.main weekly <file.xlsx>')
            sys.exit(1)
        cmd_weekly(sys.argv[2])
    elif command == 'weekly-all':
        cmd_weekly_all()
    elif command == 'monthly':
        cmd_monthly()
    else:
        print(f'  Unknown command: {command}')
        print(__doc__)
        sys.exit(1)
if __name__ == '__main__':
    main()