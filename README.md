# Atlas of Insights — Superstore Dashboard

A full-stack business intelligence dashboard built with Flask + Pandas + Chart.js.

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run
python app.py

# 3. Open browser
http://127.0.0.1:5000
```

## Login Credentials

| Username | Password  |
|----------|-----------|
| admin    | atlas2024 |
| demo     | demo123   |

## Enable AI Chatbot

The chatbot routes all API calls through the Flask backend (your key is never in the browser).

Set your Anthropic API key as an environment variable before running:

**macOS / Linux:**
```bash
export ANTHROPIC_API_KEY=sk-ant-your-key-here
python app.py
```

**Windows (PowerShell):**
```powershell
$env:ANTHROPIC_API_KEY = "sk-ant-your-key-here"
python app.py
```

**VS Code:** Add your key to `.vscode/launch.json` in the `env` block (already has a commented placeholder).

## Project Structure

```
superstore_dashboard/
├── app.py                  # Flask app, all routes & API
├── requirements.txt
├── data/
│   └── superstore.csv      # 500-row Superstore dataset
├── static/
│   └── style.css           # Dark theme, all styles
├── templates/
│   ├── _nav.html           # Shared sidebar navigation
│   ├── login.html          # Login page
│   ├── index.html          # Dashboard (KPIs + 10 charts)
│   ├── analytics.html      # Filterable data table
│   ├── chatbot.html        # AI assistant interface
│   ├── tips.html           # Data-driven sales tips
│   └── errors.html         # Common sales errors analysis
└── .vscode/
    └── launch.json         # VS Code debug config
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/chart-data` | GET | Dashboard KPIs + chart datasets. Params: `region`, `year`, `segment` |
| `/analytics-data` | GET | Paginated table. Params: `category`, `subcat`, `ship_mode`, `region`, `state`, `search`, `page` |
| `/api/chat` | POST | AI chatbot proxy (requires `ANTHROPIC_API_KEY`) |

## Tech Stack

- **Backend:** Flask 3, Python 3.8+
- **Data:** Pandas, CSV (in-memory)
- **Frontend:** Vanilla JS, Chart.js 4, Jinja2 templates
- **Fonts:** Bebas Neue (display), Outfit (body), JetBrains Mono (code/mono)
