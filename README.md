# Project Health Reporting Agent

An automated Project Health Reporting Agent that reads Zycus S2P project plan Excel files, determines RAG (Red/Amber/Green) status using a defined methodology, provides plain-English reasoning, and generates executive-level presentations.

## Features

- **Robust Excel Parsing**: Automatically detects and normalizes different Zycus project plan formats (Plan B and S2P). Handles missing dates, `#UNPARSEABLE` fields, and nested hierarchies gracefully.
- **Rule-Based RAG Engine**: Calculates health scores based on Schedule Deviation, Milestone Delivery, Task Velocity, and Risk/Blockers.
- **AI-Powered Reasoning**: Uses the Groq API (Llama/Mixtral) to write executive summaries, identify risks, and suggest recommendations in plain English. Includes a seamless fallback to template-based analysis if the API is offline.
- **Weekly Excel Reports**: Generates highly formatted, boardroom-ready `.xlsx` reports with conditional formatting and structured insights.
- **Monthly Executive Presentations**: Generates dynamic `.pptx` slide decks with cross-project portfolio analysis, risk heatmaps, and trend charts.
- **GitHub Actions Ready**: Includes CI/CD workflow to run on a weekly schedule.

## Setup

1. **Prerequisites**: Python 3.10+
2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **API Key Setup (Optional but recommended)**:
   To enable AI-generated summaries, get a free API key from Groq at https://console.groq.com/keys.
   Open the `.env` file in the project directory and paste your key:
   ```env
   GROQ_API_KEY=your_api_key_here
   ```
   *(If not set, the agent will gracefully fall back to generating reports using rule-based text templates).*

## Usage

The agent provides a powerful CLI interface. Run from the project root:

```bash
# 1. Quick Console Analysis (Analyze a single file and print results)
python -m agent.main analyze "Project Plan B.xlsx"

# 2. Generate Weekly Report (For a single file)
python -m agent.main weekly "Project Plan B.xlsx"

# 3. Generate Weekly Reports for ALL .xlsx files in the directory
python -m agent.main weekly-all

# 4. Generate Monthly Executive PPTX (Synthesizes all .xlsx files in the directory)
python -m agent.main monthly
```

Outputs are automatically saved to `outputs/weekly/` and `outputs/monthly/`.

## Scheduling

### GitHub Actions (Recommended)
The repository includes `.github/workflows/weekly_report.yml`. If this code is pushed to GitHub, it will automatically run every Monday at 2:00 AM, generate the reports, and attach them as workflow artifacts.

### Local Windows Scheduling
You can also run the agent locally using the provided scripts:
- `run_weekly.bat` (Command Prompt)
- `run_weekly.ps1` (PowerShell)

You can use Windows Task Scheduler to trigger these scripts on a weekly basis.

## Design Decisions

- **Why Groq?**: The Groq API provides near-instant inference for Llama models. It is highly suitable for structured reasoning tasks where "creativity" isn't strictly required, making it perfect for summarizing project data.
- **Why exclude Budget?**: An analysis of the provided data files revealed no budget or cost data. Attempting to score a "Budget" dimension would only result in false positives or missing data flags.
- **Why separate Parser and RAG engine?**: Decoupling the data extraction (`excel_parser.py`) from the business logic (`rag_engine.py`) allows the tool to easily adapt to future Excel schema changes without touching the scoring rules.
