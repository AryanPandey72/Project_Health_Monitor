# Project Health Reporting Agent: Design & Architecture Decisions

This README outlines the problem-solving approach, assumptions, and architectural design decisions made while building the Project Health Reporting Agent. 

While setup and usage instructions are included at the bottom, the primary purpose of this document is to explain *why* the system was built the way it was to satisfy the assignment requirements.

---

## 1. Problem-Solving Approach & Architecture

### **Deterministic Scoring vs. LLM "Guesswork"**
When applying AI to structured numeric data (like project dates, % complete, and variances), Large Language Models (LLMs) are notoriously prone to hallucinations. Asking an LLM to read 500 rows of an Excel file and "guess" the RAG status often yields inconsistent and mathematically flawed results.

**Decision**: I strictly decoupled the numeric scoring from the AI generation.
- The **RAG Engine** (`rag_engine.py`) uses a hard-coded, deterministic mathematical framework to evaluate Schedule Slippage, Milestone Health, Velocity, and Risk.
- The **AI Reasoner** (`ai_reasoner.py`) is strictly used as a *translation layer*. It takes the deterministic scores and translates them into plain-English executive summaries, risks, and recommendations.

### **Separation of Concerns**
The codebase is modularized to ensure maintainability:
1. **Parser (`excel_parser.py`)**: Normalizes messy data.
2. **Engine (`rag_engine.py`)**: Calculates health scores based on facts.
3. **AI Layer (`ai_reasoner.py`)**: Provides plain-English reasoning.
4. **Presentation (`report_generator.py` / `presentation.py`)**: Handles formatting.

If the Excel schema changes next year, only the Parser needs an update. If leadership wants a different scoring weight, only the Engine is touched and no heavy changes are required.

---

## 2. Handling Messy & Incomplete Data

Upon analyzing the provided sample files (`Project Plan B.xlsx` and `S2P Project.xlsx`), two major challenges emerged:
1. **Different Schemas**: One file has 37 columns, the other has 33. The headers and column orders are completely different.
2. **Corrupt Data**: The files contain `#UNPARSEABLE` values, `#REF` errors, and many tasks lack baseline dates (meaning variance cannot be calculated).

**Decision**: The Parser automatically detects the schema based on header signatures and applies the correct mapping mapping. Instead of crashing on `#UNPARSEABLE` cells, it converts them to `None` and tracks a **"Data Confidence"** metric. If a project has 500 unparseable fields, the report generates successfully but flags the data confidence as "Low" to warn the VP reading it.

---

## 3. The Budget Dimension (Assumption)

The prompt suggested considering "Budget burn". However, a thorough programmatic analysis of both sample project plans revealed absolutely no budget, cost, or financial tracking columns.

**Decision**: The budget dimension was intentionally excluded from the RAG framework. Adding a budget scoring metric with 100% missing data would only produce false positives or "Data Not Available" noise, distracting from the actual schedule slippage.

---

## 4. Resilience & Fallbacks

What happens if the Groq API goes down, rate-limits us, or the environment variable is missing on a Monday morning when the report is due?

**Decision**: Graceful degradation. The AI layer implements a seamless fallback mechanism using Jinja2 templates. If the API call fails, the system automatically generates a deterministic, template-based text summary based on the exact same RAG scores. The weekly batch job will *never* crash due to an external network failure.

---

## 5. Automation Strategy

The assignment requested the agent be runnable on a weekly schedule.

**Decision**: I provided a two-pronged automation approach:
1. **Cloud-Native**: A GitHub Actions workflow (`.github/workflows/weekly_report.yml`) that runs via a cron trigger every Monday at 2:00 AM, requiring zero local infrastructure.
2. **Local Fallback**: `run_weekly.bat` and `run_weekly.ps1` scripts that can be easily hooked into Windows Task Scheduler for local execution.

---

## Setup & Usage Instructions

### Prerequisites
- Python 3.10+
- `pip install -r requirements.txt`

### API Key (Optional but recommended)
To enable the AI-generated summaries, get a free API key from [Groq](https://console.groq.com/keys).
Edit the `.env` file in the project root:
```env
GROQ_API_KEY=your_api_key_here
```
*(If omitted, the agent uses the fallback template system).*

### CLI Commands
Run these from the project root directory:

```bash
# 1. Quick Console Analysis (Analyze a single file without generating reports)
python -m agent.main analyze "Project Plan B.xlsx"

# 2. Generate Weekly Report (For a single file)
python -m agent.main weekly "Project Plan B.xlsx"

# 3. Generate Weekly Reports for ALL .xlsx files in the directory
python -m agent.main weekly-all

# 4. Generate Monthly Executive PPTX (Synthesizes all .xlsx files into a 7-slide deck)
python -m agent.main monthly
```

Outputs are automatically saved to the `outputs/weekly/` and `outputs/monthly/` folders.
