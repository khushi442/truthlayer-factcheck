import streamlit as st
import anthropic
import pdfplumber
import json
import re
import time
from datetime import datetime
from duckduckgo_search import DDGS

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="TruthLayer · AI Fact-Checker",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'Space Grotesk', sans-serif;
}

.stApp {
    background: #0a0e1a;
    color: #e2e8f0;
}

/* Header */
.hero-header {
    text-align: center;
    padding: 2.5rem 0 1.5rem;
}
.hero-title {
    font-size: 3.2rem;
    font-weight: 700;
    background: linear-gradient(135deg, #00d4ff, #7c3aed, #00d4ff);
    background-size: 200% 200%;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: gradient 4s ease infinite;
    letter-spacing: -1px;
    margin-bottom: 0.3rem;
}
@keyframes gradient {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}
.hero-sub {
    color: #64748b;
    font-size: 1.05rem;
    font-weight: 400;
    letter-spacing: 0.5px;
}

/* Upload box */
.upload-zone {
    background: linear-gradient(145deg, #111827, #1e293b);
    border: 2px dashed #334155;
    border-radius: 16px;
    padding: 2rem;
    text-align: center;
    transition: border-color 0.3s;
}

/* Result cards */
.claim-card {
    background: #111827;
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
    margin: 0.8rem 0;
    border-left: 4px solid;
    position: relative;
}
.card-verified { border-color: #10b981; }
.card-inaccurate { border-color: #f59e0b; }
.card-false { border-color: #ef4444; }

.verdict-badge {
    display: inline-block;
    padding: 3px 12px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.8px;
    text-transform: uppercase;
    margin-bottom: 0.5rem;
}
.badge-verified { background: #064e3b; color: #34d399; }
.badge-inaccurate { background: #451a03; color: #fbbf24; }
.badge-false { background: #450a0a; color: #f87171; }

.claim-text {
    font-size: 1rem;
    font-weight: 500;
    color: #f1f5f9;
    margin-bottom: 0.4rem;
    font-family: 'Space Grotesk', sans-serif;
}
.evidence-text {
    font-size: 0.88rem;
    color: #94a3b8;
    line-height: 1.55;
}
.source-link {
    font-size: 0.78rem;
    color: #7c3aed;
    font-family: 'JetBrains Mono', monospace;
    word-break: break-all;
}

/* Stats bar */
.stats-row {
    display: flex;
    gap: 1rem;
    margin: 1.5rem 0;
}
.stat-card {
    flex: 1;
    background: #111827;
    border-radius: 10px;
    padding: 1rem;
    text-align: center;
}
.stat-num { font-size: 2rem; font-weight: 700; }
.stat-label { font-size: 0.8rem; color: #64748b; margin-top: 2px; }
.num-verified { color: #10b981; }
.num-inaccurate { color: #f59e0b; }
.num-false { color: #ef4444; }
.num-total { color: #00d4ff; }

/* Progress step */
.step-row {
    display: flex;
    align-items: center;
    gap: 0.7rem;
    padding: 0.5rem 0;
    color: #94a3b8;
    font-size: 0.92rem;
}
.step-dot {
    width: 10px; height: 10px;
    border-radius: 50%;
    background: #00d4ff;
    flex-shrink: 0;
    animation: pulse 1.2s ease-in-out infinite;
}
@keyframes pulse {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.4; transform: scale(0.7); }
}
</style>
""", unsafe_allow_html=True)


# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero-header">
    <div class="hero-title">🔍 TruthLayer</div>
    <div class="hero-sub">AI-powered fact-checking · Upload a PDF · Get instant claim verification</div>
</div>
""", unsafe_allow_html=True)

st.divider()

# ── Helper functions ──────────────────────────────────────────────────────────

def extract_text_from_pdf(uploaded_file) -> str:
    """Extract all text from a PDF file."""
    with pdfplumber.open(uploaded_file) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
    return "\n".join(pages)


def extract_claims_with_claude(text: str, client: anthropic.Anthropic) -> list[dict]:
    """Use Claude to extract specific verifiable claims from the text."""
    prompt = f"""You are a meticulous fact-extraction expert.

Read this document carefully and extract ALL specific, verifiable claims including:
- Statistics and percentages (e.g., "revenue grew 47%")
- Dates and timelines (e.g., "launched in 2019")
- Financial figures (e.g., "valued at $5 billion")
- Technical specifications (e.g., "processes 1 million requests/sec")
- Named facts about companies, products, or people
- Market size claims (e.g., "the market is worth $200 billion")

For each claim return ONLY a JSON array (no markdown, no explanation) with objects:
{{
  "claim": "<exact claim as stated in document>",
  "category": "<Stats|Date|Financial|Technical|Market|Company|Other>",
  "context": "<one sentence of surrounding context>"
}}

Document:
\"\"\"
{text[:8000]}
\"\"\"

Return ONLY the JSON array. No preamble. No backticks."""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}]
    )
    raw = response.content[0].text.strip()
    # Strip any accidental markdown fences
    raw = re.sub(r"^```json\s*|^```\s*|```$", "", raw, flags=re.MULTILINE).strip()
    return json.loads(raw)


def web_search(query: str) -> list[dict]:
    """Search DuckDuckGo for evidence about a claim."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=4))
        return results
    except Exception:
        return []


def verify_claim_with_claude(claim: dict, search_results: list[dict], client: anthropic.Anthropic) -> dict:
    """Use Claude to assess a claim given web evidence."""
    evidence_text = ""
    sources = []
    for r in search_results:
        evidence_text += f"\nSource: {r.get('href', '')}\nTitle: {r.get('title', '')}\nSnippet: {r.get('body', '')}\n---"
        if r.get("href"):
            sources.append(r["href"])

    prompt = f"""You are a rigorous fact-checker. Assess this claim using the web evidence provided.

CLAIM: "{claim['claim']}"
CATEGORY: {claim['category']}
CONTEXT: {claim['context']}

WEB EVIDENCE:
{evidence_text or "No results found."}

Based only on the evidence above, return a JSON object (no markdown, no backticks):
{{
  "verdict": "<Verified|Inaccurate|False>",
  "confidence": "<High|Medium|Low>",
  "explanation": "<2-3 sentence explanation of your verdict>",
  "correct_fact": "<if Inaccurate or False, state the correct or most recent fact; else leave empty>"
}}

Rules:
- Verified = evidence clearly confirms the claim
- Inaccurate = claim is partially wrong, outdated, or misrepresented
- False = claim is clearly contradicted by evidence, or fabricated with no evidence

Return ONLY the JSON. No preamble."""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}]
    )
    raw = response.content[0].text.strip()
    raw = re.sub(r"^```json\s*|^```\s*|```$", "", raw, flags=re.MULTILINE).strip()
    result = json.loads(raw)
    result["claim"] = claim["claim"]
    result["category"] = claim["category"]
    result["sources"] = sources[:2]
    return result


def render_result_card(r: dict):
    verdict = r.get("verdict", "Unknown")
    card_class = {"Verified": "card-verified", "Inaccurate": "card-inaccurate", "False": "card-false"}.get(verdict, "card-false")
    badge_class = {"Verified": "badge-verified", "Inaccurate": "badge-inaccurate", "False": "badge-false"}.get(verdict, "badge-false")
    icon = {"Verified": "✅", "Inaccurate": "⚠️", "False": "❌"}.get(verdict, "❓")

    correct_fact_html = ""
    if r.get("correct_fact"):
        correct_fact_html = f'<div style="margin-top:0.5rem;padding:0.5rem 0.8rem;background:#1e293b;border-radius:6px;font-size:0.85rem;color:#e2e8f0;"><strong style="color:#00d4ff;">Correct fact:</strong> {r["correct_fact"]}</div>'

    sources_html = ""
    if r.get("sources"):
        links = " ".join([f'<div class="source-link">↗ {s}</div>' for s in r["sources"]])
        sources_html = f'<div style="margin-top:0.6rem;">{links}</div>'

    st.markdown(f"""
    <div class="claim-card {card_class}">
        <div class="verdict-badge {badge_class}">{icon} {verdict} · {r.get("confidence","–")} confidence · {r.get("category","")}</div>
        <div class="claim-text">"{r["claim"]}"</div>
        <div class="evidence-text">{r.get("explanation","")}</div>
        {correct_fact_html}
        {sources_html}
    </div>
    """, unsafe_allow_html=True)


# ── Main UI ───────────────────────────────────────────────────────────────────

col1, col2 = st.columns([1.2, 1], gap="large")

with col1:
    st.markdown("### 📄 Upload Document")
    api_key = st.text_input(
        "Anthropic API Key",
        type="password",
        placeholder="sk-ant-...",
        help="Your key is never stored. Used only for this session."
    )
    uploaded = st.file_uploader("Drop a PDF here", type=["pdf"], label_visibility="collapsed")

    if uploaded:
        st.success(f"📎 {uploaded.name} ({round(uploaded.size/1024, 1)} KB)")

    run_btn = st.button("🔍 Run Fact-Check", type="primary", use_container_width=True, disabled=not (uploaded and api_key))

with col2:
    st.markdown("### ℹ️ How it works")
    st.markdown("""
1. **Extract** — Claude reads your PDF and pulls every specific, verifiable claim
2. **Search** — Each claim is cross-referenced against live web data via DuckDuckGo
3. **Verify** — Claude assesses each claim: Verified, Inaccurate, or False
4. **Report** — You get a full breakdown with evidence and corrected facts
    """)
    st.info("🧪 **Trap Doc Ready** — Upload any PDF with intentional lies or outdated stats to test detection accuracy.")

st.divider()

# ── Processing ────────────────────────────────────────────────────────────────
if run_btn and uploaded and api_key:
    client = anthropic.Anthropic(api_key=api_key)
    results = []

    progress_area = st.empty()

    try:
        # Step 1: Extract PDF text
        with progress_area.container():
            st.markdown('<div class="step-row"><div class="step-dot"></div>Extracting text from PDF…</div>', unsafe_allow_html=True)
        pdf_text = extract_text_from_pdf(uploaded)

        if not pdf_text.strip():
            st.error("Could not extract text from this PDF. Please ensure it's not a scanned image-only file.")
            st.stop()

        # Step 2: Extract claims
        with progress_area.container():
            st.markdown('<div class="step-row"><div class="step-dot"></div>Identifying verifiable claims with Claude…</div>', unsafe_allow_html=True)
        claims = extract_claims_with_claude(pdf_text, client)

        if not claims:
            st.warning("No specific verifiable claims found in this document.")
            st.stop()

        progress_area.empty()
        st.markdown(f"### 📋 Found **{len(claims)}** claims to verify")

        # Step 3: Verify each claim
        progress_bar = st.progress(0, text="Verifying claims against the web…")

        for i, claim in enumerate(claims):
            query = f"{claim['claim']} {claim.get('category','')} fact check"
            search_results = web_search(query)
            result = verify_claim_with_claude(claim, search_results, client)
            results.append(result)
            progress_bar.progress((i + 1) / len(claims), text=f"Verified {i+1}/{len(claims)} claims…")
            time.sleep(0.3)  # gentle rate limiting

        progress_bar.empty()

        # ── Results ──────────────────────────────────────────────────────────
        verified   = [r for r in results if r["verdict"] == "Verified"]
        inaccurate = [r for r in results if r["verdict"] == "Inaccurate"]
        false_     = [r for r in results if r["verdict"] == "False"]

        st.markdown(f"""
        <div class="stats-row">
            <div class="stat-card">
                <div class="stat-num num-total">{len(results)}</div>
                <div class="stat-label">Total Claims</div>
            </div>
            <div class="stat-card">
                <div class="stat-num num-verified">{len(verified)}</div>
                <div class="stat-label">✅ Verified</div>
            </div>
            <div class="stat-card">
                <div class="stat-num num-inaccurate">{len(inaccurate)}</div>
                <div class="stat-label">⚠️ Inaccurate</div>
            </div>
            <div class="stat-card">
                <div class="stat-num num-false">{len(false_)}</div>
                <div class="stat-label">❌ False</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Trust score
        score = round((len(verified) / len(results)) * 100) if results else 0
        score_color = "#10b981" if score >= 70 else "#f59e0b" if score >= 40 else "#ef4444"
        st.markdown(f'<div style="text-align:center;margin:0.5rem 0 1.5rem;font-size:1.1rem;color:{score_color};font-weight:600;">Document Trust Score: {score}%</div>', unsafe_allow_html=True)

        # Show results by verdict group
        if false_:
            st.markdown("#### ❌ False Claims")
            for r in false_:
                render_result_card(r)

        if inaccurate:
            st.markdown("#### ⚠️ Inaccurate / Outdated Claims")
            for r in inaccurate:
                render_result_card(r)

        if verified:
            with st.expander(f"✅ Verified Claims ({len(verified)})", expanded=False):
                for r in verified:
                    render_result_card(r)

        # Download report
        report_lines = [f"TruthLayer Fact-Check Report\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\nFile: {uploaded.name}\n{'='*60}\n"]
        for r in results:
            report_lines.append(f"[{r['verdict']}] {r['claim']}\n  → {r['explanation']}")
            if r.get("correct_fact"):
                report_lines.append(f"  ✓ Correct: {r['correct_fact']}")
            report_lines.append("")

        st.download_button(
            "📥 Download Full Report (.txt)",
            "\n".join(report_lines),
            file_name=f"truthlayer_report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
            mime="text/plain",
            use_container_width=True,
        )

    except json.JSONDecodeError:
        st.error("Claude returned an unexpected format. Please try again.")
    except anthropic.AuthenticationError:
        st.error("Invalid API key. Please check and try again.")
    except Exception as e:
        st.error(f"An error occurred: {str(e)}")
