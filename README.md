# Backlog Governance AI Assistant

AI-powered backlog governance platform designed to automate ticket analysis, governance review, reporting, and stakeholder decision support.

## Features

- AI-powered backlog analysis
- Priority recommendations
- Risk assessment
- Duplicate ticket detection
- Governance report generation
- Human approval workflow
- Export to Excel/PDF
- Outlook integration (planned)
- ServiceNow integration (planned)

## Architecture

Frontend
↓
Backend APIs
↓
AI Services (OpenAI)
↓
Governance Engine
↓
Report Generation

## Tech Stack

- Python
- Streamlit
- OpenAI
- Pandas
- Excel Automation
- Workflow Automation

## Installation

```bash
git clone https://github.com/yourusername/backlog-governance-ai-assistant.git

cd backlog-governance-ai-assistant

python -m venv venv

venv\Scripts\activate

pip install -r requirements.txt

cd D:\Projects\Backlog_Governance_AI_Agent
uv run streamlit run backlog_governance_ai/main.py
```