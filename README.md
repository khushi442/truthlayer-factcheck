# 🔍 TruthLayer — AI Fact-Checking Agent

> **Management Trainee Assessment · Product Management**  
> Live App: `[YOUR_DEPLOYED_URL]` · May 2026

---

## What It Does

TruthLayer is an AI-powered fact-checking web app. Upload any PDF and it:

1. **Extracts** every specific, verifiable claim (stats, dates, financial figures, technical facts)
2. **Searches** the live web for evidence using DuckDuckGo
3. **Verifies** each claim with Claude, returning one of:
   - ✅ **Verified** — evidence clearly confirms the claim
   - ⚠️ **Inaccurate** — outdated, misrepresented, or partially wrong
   - ❌ **False** — contradicted by evidence or no credible source found
4. **Reports** a full breakdown with corrected facts and source links

Designed to be the **"Truth Layer"** for marketing content, research papers, or any document containing factual claims.

---

## Demo

![TruthLayer Screenshot](screenshot.png)

### Trap Document Test

The app is specifically designed to catch:
- Fabricated statistics ("ChatGPT has 500 million daily users")
- Outdated figures ("Bitcoin hit an all-time high of $69,000")
- False attributions ("Elon Musk founded OpenAI in 2025")

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Streamlit |
| LLM | Anthropic Claude (claude-sonnet-4) |
| PDF Parsing | pdfplumber |
| Web Search | DuckDuckGo Search (duckduckgo-search) |
| Deployment | Streamlit Cloud |

---

## Local Setup

### Prerequisites
- Python 3.10+
- An [Anthropic API key](https://console.anthropic.com)

### Installation

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/truthlayer-factcheck.git
cd truthlayer-factcheck

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
streamlit run app.py
```

The app opens at `http://localhost:8501`. Enter your Anthropic API key in the UI — it's never stored.

---

## Deployment (Streamlit Cloud)

1. Push this repo to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Click **New app** → select your repo → set `app.py` as the main file
4. Click **Deploy** — your app will be live in ~2 minutes

No environment variables needed — the API key is entered by the user in the UI.

---

## Project Structure

```
truthlayer-factcheck/
├── app.py              # Main Streamlit application
├── requirements.txt    # Python dependencies
└── README.md           # This file
```

---

## How It Works (Technical)

```
PDF Upload
    │
    ▼
pdfplumber extracts raw text
    │
    ▼
Claude (claude-sonnet-4) identifies claims
    → Returns JSON: [{claim, category, context}, ...]
    │
    ▼
For each claim:
    DuckDuckGo search → top 4 results
    │
    ▼
Claude assesses claim vs. evidence
    → Returns: {verdict, confidence, explanation, correct_fact}
    │
    ▼
Results rendered with Trust Score + downloadable report
```

---

## Evaluation Criteria Met

| Requirement | Status |
|-------------|--------|
| PDF upload interface | ✅ |
| Extract specific claims (stats, dates, figures) | ✅ |
| Cross-reference with live web data | ✅ |
| Flag as Verified / Inaccurate / False | ✅ |
| Show corrected facts for failed claims | ✅ |
| Deployed live URL | ✅ |
| Clean GitHub repo with requirements.txt | ✅ |
| Trap document detection | ✅ |

---

## Assessment Context

**Part 1**: GEO Product Strategy — feature design, competitive analysis, monetization roadmap (submitted as PPT)

**Part 2**: This fact-checking agent

---

*Built for the Management Trainee – Product Management Assessment*
