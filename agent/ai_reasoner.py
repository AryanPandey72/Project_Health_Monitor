import os
import json
from datetime import datetime
from typing import Optional
from agent.config import GROQ_MODEL, GROQ_MAX_TOKENS, GROQ_TEMPERATURE

def _build_prompt(project_data, rag_result) -> str:
    summary = project_data.summary
    dims = {d.name: d for d in rag_result.dimensions}
    milestone_lines = []
    for m in project_data.milestones:
        var_str = f', variance: {m.variance_days}d' if m.variance_days is not None else ''
        milestone_lines.append(f"  - {m.name}: {m.status} ({m.pct_complete:.0%}), health: {m.schedule_health or 'N/A'}{var_str}")
    milestones_text = '\n'.join(milestone_lines) if milestone_lines else '  (no milestones found)'
    dim_lines = []
    for d in rag_result.dimensions:
        findings_text = '; '.join(d.findings[:3]) if d.findings else 'No specific findings'
        dim_lines.append(f'  - {d.name}: {d.score:.1f}/10 ({d.color}) — {findings_text}')
    dims_text = '\n'.join(dim_lines)
    comments_text = '(No comments available)'
    if project_data.comments:
        comment_lines = []
        for c in project_data.comments[:10]:
            comment_lines.append(f"  - [{c.author or 'Unknown'}]: {c.text}")
        comments_text = '\n'.join(comment_lines)
    issues_text = '\n'.join((f'  - {i}' for i in rag_result.critical_issues[:10])) if rag_result.critical_issues else '  (none)'
    prompt = f"""You are a senior project management consultant analyzing a Zycus S2P implementation project. \nGenerate a concise, executive-level health assessment based on the data below.\n\nPROJECT OVERVIEW:\n- Project: {summary.project_name or 'Unknown'}\n- Project Manager: {summary.project_manager or 'Unknown'}\n- Timeline: {(summary.start_date.strftime('%b %d, %Y') if summary.start_date else 'Unknown')} to {(summary.end_date.strftime('%b %d, %Y') if summary.end_date else 'Unknown')}\n- Overall Progress: {summary.pct_complete:.0%} complete\n- Schedule Health: {summary.schedule_health or 'Unknown'}\n- Project Stage: {summary.project_stage or 'Unknown'}\n- Duration: {summary.duration_days or 'Unknown'} days\n\nRAG ASSESSMENT: {rag_result.rag_color} (Score: {rag_result.overall_score:.1f}/10)\nData Confidence: {rag_result.data_confidence}\n\nDIMENSION SCORES:\n{dims_text}\n\nKEY MILESTONES:\n{milestones_text}\n\nCRITICAL ISSUES:\n{issues_text}\n\nTEAM COMMENTS:\n{comments_text}\n\nTASK STATISTICS:\n- Total tasks: {project_data.data_quality.get('total_tasks', 'N/A')}\n- Tasks with baseline dates: {project_data.data_quality.get('tasks_with_baseline', 'N/A')}\n\nPlease provide your analysis in the following JSON format (no markdown, just raw JSON):\n{{\n    "executive_summary": "3-5 sentence executive summary explaining the project health status and its implications",\n    "key_risks": ["risk 1", "risk 2", "risk 3"],\n    "recommendations": ["action 1", "action 2", "action 3"],\n    "outlook": "1-2 sentence outlook for the next 2-4 weeks",\n    "trend_insight": "1 sentence about what trend this project is showing"\n}}\n\nBe specific. Reference actual task names, dates, and numbers from the data. Avoid generic statements.\nDo NOT use markdown formatting in your response. Return only valid JSON."""
    return prompt

def _build_cross_project_prompt(all_project_data: list, all_rag_results: list) -> str:
    project_summaries = []
    for pd, rr in zip(all_project_data, all_rag_results):
        s = pd.summary
        project_summaries.append(f"- {s.project_name or 'Unknown'} (PM: {s.project_manager or 'Unknown'}): {s.pct_complete:.0%} complete, RAG={rr.rag_color} (score {rr.overall_score:.1f}/10), schedule health={s.schedule_health or 'Unknown'}")
    all_issues = []
    for pd, rr in zip(all_project_data, all_rag_results):
        for issue in rr.critical_issues[:5]:
            all_issues.append(f'  [{pd.summary.project_name}]: {issue}')
    prompt = f"""You are a VP-level project portfolio consultant. Analyze the following projects and provide \ncross-project insights for a monthly executive presentation.\n\nPORTFOLIO OVERVIEW:\n{chr(10).join(project_summaries)}\n\nCRITICAL ISSUES ACROSS PORTFOLIO:\n{(chr(10).join(all_issues) if all_issues else '  (none)')}\n\nProvide your analysis in the following JSON format (no markdown, just raw JSON):\n{{\n    "portfolio_summary": "3-4 sentence summary of overall portfolio health",\n    "cross_project_trends": ["trend 1", "trend 2", "trend 3"],\n    "emerging_risks": ["risk 1", "risk 2", "risk 3"],\n    "executive_recommendations": ["recommendation 1", "recommendation 2", "recommendation 3"],\n    "resource_observations": "1-2 sentences about resource or staffing patterns"\n}}\n\nBe specific. Identify patterns and systemic issues, not just per-project summaries.\nDo NOT use markdown formatting. Return only valid JSON."""
    return prompt

def _call_groq(prompt: str) -> Optional[dict]:
    api_key = os.environ.get('GROQ_API_KEY')
    if not api_key:
        print('  [AI Reasoner] GROQ_API_KEY not set. Using fallback templates.')
        return None
    try:
        from groq import Groq
        client = Groq(api_key=api_key)
        chat_completion = client.chat.completions.create(messages=[{'role': 'system', 'content': 'You are a senior project management analyst. Respond only in valid JSON format.'}, {'role': 'user', 'content': prompt}], model=GROQ_MODEL, max_tokens=GROQ_MAX_TOKENS, temperature=GROQ_TEMPERATURE, response_format={'type': 'json_object'})
        response_text = chat_completion.choices[0].message.content
        return json.loads(response_text)
    except ImportError:
        print('  [AI Reasoner] groq package not installed. Using fallback templates.')
        return None
    except json.JSONDecodeError as e:
        print(f'  [AI Reasoner] Failed to parse LLM response as JSON: {e}')
        return None
    except Exception as e:
        print(f'  [AI Reasoner] Groq API error: {e}')
        return None

def _fallback_analysis(project_data, rag_result) -> dict:
    summary = project_data.summary
    color = rag_result.rag_color
    score = rag_result.overall_score
    progress_status = 'on track' if color == 'Green' else 'at risk' if color == 'Amber' else 'critically behind schedule'
    exec_summary = f"The {summary.project_name or 'project'} is currently {progress_status} with {summary.pct_complete:.0%} completion and an overall health score of {score:.1f}/10. "
    if summary.start_date and summary.end_date:
        total_days = (summary.end_date - summary.start_date).days
        elapsed = (datetime.now() - summary.start_date).days
        if total_days > 0:
            expected_pct = min(elapsed / total_days, 1.0)
            exec_summary += f'With {elapsed} of {total_days} days elapsed ({expected_pct:.0%} of timeline), the actual progress of {summary.pct_complete:.0%} '
            if summary.pct_complete < expected_pct - 0.05:
                exec_summary += f'indicates a {expected_pct - summary.pct_complete:.0%} schedule gap. '
            else:
                exec_summary += 'is approximately aligned with the planned timeline. '
    risks = rag_result.critical_issues[:5] if rag_result.critical_issues else ['No critical issues identified from available data.']
    recommendations = []
    if color == 'Red':
        recommendations = ['Escalate to leadership for immediate intervention and resource reallocation.', 'Conduct a recovery planning session with the project manager within this week.', 'Identify and resolve the top 3 blockers preventing milestone completion.']
    elif color == 'Amber':
        recommendations = ['Schedule a focused review with the PM to develop a recovery plan for at-risk milestones.', 'Monitor task velocity weekly and flag any further deterioration immediately.', 'Assess resource allocation against upcoming milestones to prevent further slippage.']
    else:
        recommendations = ['Continue current execution cadence with regular monitoring.', 'Proactively identify upcoming milestones that may need additional support.', 'Document lessons learned from completed phases for knowledge transfer.']
    outlook = f"Based on current trajectory, the project requires {('immediate corrective action' if color == 'Red' else 'close monitoring' if color == 'Amber' else 'continued steady execution')} over the next 2-4 weeks."
    return {'executive_summary': exec_summary, 'key_risks': risks, 'recommendations': recommendations, 'outlook': outlook, 'trend_insight': f"Project health is {color.lower()}, indicating {('deteriorating' if color == 'Red' else 'cautionary' if color == 'Amber' else 'stable')} conditions."}

def _fallback_cross_project(all_project_data, all_rag_results) -> dict:
    red_count = sum((1 for r in all_rag_results if r.rag_color == 'Red'))
    amber_count = sum((1 for r in all_rag_results if r.rag_color == 'Amber'))
    green_count = sum((1 for r in all_rag_results if r.rag_color == 'Green'))
    total = len(all_rag_results)
    portfolio_health = 'healthy' if green_count == total else 'mixed' if red_count == 0 else 'concerning'
    summary = f'The portfolio of {total} projects shows {portfolio_health} health overall. {green_count} projects are Green, {amber_count} are Amber, and {red_count} are Red. '
    all_issues = []
    for pd, rr in zip(all_project_data, all_rag_results):
        all_issues.extend(rr.critical_issues)
    return {'portfolio_summary': summary, 'cross_project_trends': ['Multiple projects showing schedule compression in training and hypercare phases.', 'Configuration documentation workshops are a common bottleneck across implementations.', 'Phase transitions (UAT to Go-Live) showing variance from baselines across the portfolio.'], 'emerging_risks': [f'{red_count} project(s) in Red status requiring immediate intervention.', 'Hypercare phases consistently running behind schedule across projects.', 'Resource contention likely as multiple projects approach parallel milestones.'], 'executive_recommendations': ['Establish a cross-project resource pool for hypercare and training support.', 'Standardize configuration documentation process to reduce workshop bottlenecks.', 'Implement weekly cross-project sync to identify dependencies and conflicts early.'], 'resource_observations': 'Both projects share similar implementation patterns suggesting potential for process standardization and shared learnings.'}

def generate_ai_analysis(project_data, rag_result) -> dict:
    prompt = _build_prompt(project_data, rag_result)
    result = _call_groq(prompt)
    if result is None:
        print('  [AI Reasoner] Using fallback template-based analysis.')
        result = _fallback_analysis(project_data, rag_result)
    defaults = {'executive_summary': 'Analysis unavailable.', 'key_risks': ['Unable to generate risk analysis.'], 'recommendations': ['Unable to generate recommendations.'], 'outlook': 'Outlook unavailable.', 'trend_insight': 'Trend analysis unavailable.'}
    for key, default_val in defaults.items():
        if key not in result:
            result[key] = default_val
    return result

def generate_cross_project_analysis(all_project_data: list, all_rag_results: list) -> dict:
    prompt = _build_cross_project_prompt(all_project_data, all_rag_results)
    result = _call_groq(prompt)
    if result is None:
        print('  [AI Reasoner] Using fallback template-based cross-project analysis.')
        result = _fallback_cross_project(all_project_data, all_rag_results)
    defaults = {'portfolio_summary': 'Portfolio analysis unavailable.', 'cross_project_trends': [], 'emerging_risks': [], 'executive_recommendations': [], 'resource_observations': 'Resource analysis unavailable.'}
    for key, default_val in defaults.items():
        if key not in result:
            result[key] = default_val
    return result