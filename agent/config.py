from datetime import datetime
RAG_GREEN_MIN = 7.0
RAG_AMBER_MIN = 4.0
DIMENSION_WEIGHTS = {'schedule_health': 0.4, 'milestone_health': 0.25, 'task_velocity': 0.2, 'risk_blockers': 0.15}
DATA_CONFIDENCE_HIGH_BASELINE_PCT = 0.7
DATA_CONFIDENCE_HIGH_PARSEABLE_PCT = 0.95
DATA_CONFIDENCE_LOW_BASELINE_PCT = 0.3
DATA_CONFIDENCE_LOW_PARSEABLE_PCT = 0.85
SCHEDULE_DEVIATION_EXCELLENT = 0.05
SCHEDULE_DEVIATION_CRITICAL = 0.4
MILESTONE_RED_PENALTY = 2.0
MILESTONE_VARIANCE_CAP_DAYS = 20
MILESTONE_SCORE_CAP = 3.0
RISK_ONHOLD_PENALTY = 1.0
RISK_RED_THRESHOLD = 0.15
RISK_VARIANCE_OUTLIER_DAYS = 20
RISK_VARIANCE_PENALTY = 2.0
RISK_AT_RISK_PENALTY = 3.0
PLAN_B_COLUMNS = {'ancestors': 5, 'project_manager': 6, 'phase_milestone': 7, 'area': 8, 'at_risk': 9, 'schedule_health': 10, 'task_name': 11, 'status': 12, 'pct_complete': 13, 'start_date': 14, 'end_date': 15, 'priority': 16, 'owner': 17, 'on_hold': 18, 'not_applicable': 19, 'duration': 20, 'predecessors': 21, 'total_float': 22, 'critical': 23, 'baseline_start': 24, 'baseline_finish': 25, 'variance': 26, 'status_comment': 27, 'assigned_to': 31, 'baseline_start2': 34, 'baseline_finish2': 35, 'variance2': 36}
S2P_COLUMNS = {'project_name': 0, 'project_category': 1, 'ancestors': 2, 'project_manager': 3, 'level': 4, 'phase_milestone': 5, 'at_risk': 6, 'schedule_health': 7, 'task_name': 8, 'status': 9, 'start_date': 10, 'end_date': 11, 'pct_complete': 12, 'on_hold': 13, 'not_applicable': 14, 'duration': 15, 'predecessors': 16, 'description': 17, 'owner': 18, 'ownership': 19, 'priority': 20, 'total_float': 21, 'critical': 22, 'baseline_start': 23, 'baseline_finish': 24, 'variance': 25, 'status_comment': 26, 'area': 27, 'comments': 28, 'assigned_to': 29, 'rag': 32}
STATUS_COMPLETED = 'Completed'
STATUS_IN_PROGRESS = 'In Progress'
STATUS_NOT_STARTED = 'Not Started'
STATUS_ON_HOLD = 'On Hold'
STATUS_NOT_APPLICABLE = 'Not Applicable'
HEALTH_GREEN = 'Green'
HEALTH_YELLOW = 'Yellow'
HEALTH_RED = 'Red'
OUTPUT_DIR = 'outputs'
WEEKLY_DIR = f'{OUTPUT_DIR}/weekly'
MONTHLY_DIR = f'{OUTPUT_DIR}/monthly'
GROQ_MODEL = 'llama-3.1-8b-instant'
GROQ_MAX_TOKENS = 2048
GROQ_TEMPERATURE = 0.3

def get_report_date():
    return datetime.now().strftime('%Y-%m-%d')

def get_report_week():
    now = datetime.now()
    return f'W{now.isocalendar()[1]:02d}-{now.year}'