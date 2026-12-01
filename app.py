# ---- Must run BEFORE importing crewai --------------------------------------
import os

os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
os.environ["OTEL_SDK_DISABLED"] = "true"
try:  # Streamlit Cloud has an old SQLite; this swaps in a newer one
    __import__("pysqlite3")
    import sys
    sys.modules["sqlite3"] = sys.modules.pop("pysqlite3")
except ImportError:
    pass
# -----------------------------------------------------------------------------

import json
from datetime import datetime
from pathlib import Path

import streamlit as st

from src.agent import run_check
from src.extractor import extract_text
from src.rules_checker import format_findings, run_rule_checks

st.set_page_config(page_title="AI Government Form Error Checker", page_icon="📝", layout="wide")
st.title("📝 AI Government Form Error Checker")
st.caption("Upload a scanned form (image) or PDF and get an error report.")

# ---- API key: read ONLY from Streamlit secrets --------------------------------
try:
    api_key = st.secrets["GROQ_API_KEY"]
except Exception:
    api_key = ""

with st.sidebar:
    st.header("Settings")
    st.markdown("**Model:** `openai/gpt-oss-120b`")
    if api_key:
        st.success("Groq API key loaded from Streamlit secrets")
    else:
        st.error("GROQ_API_KEY not found in Streamlit secrets")
    st.info("Never upload documents with real personal data to a public demo.")

if not api_key:
    st.error(
        "Add your key in Streamlit Cloud: **Manage app → Settings → Secrets**, then paste:\n\n"
        '`GROQ_API_KEY = "gsk_your_key_here"`'
    )
    st.stop()

uploaded = st.file_uploader("Upload form", type=["png", "jpg", "jpeg", "pdf"])
form_hint = st.text_input("Form type (optional)", placeholder="e.g. CNIC application, passport form")

if uploaded and st.button("Check form", type="primary"):
    file_bytes = uploaded.getvalue()

    with st.spinner("Reading the document..."):
        try:
            text, method = extract_text(file_bytes, uploaded.name)
        except Exception as e:
            st.error(f"Could not read the file: {e}")
            st.stop()

    if len(text.strip()) < 20:
        st.warning("Almost no text was found. Try a clearer, higher-resolution file.")
        st.stop()

    left, right = st.columns(2)
    with left:
        st.subheader("Document")
        if uploaded.name.lower().endswith(".pdf"):
            st.write(f"PDF read using: **{method}**")
        else:
            st.image(file_bytes)
        with st.expander("Extracted text"):
            st.text(text)

    findings = run_rule_checks(text)
    with right:
        st.subheader("Rule-based pre-check")
        st.markdown(format_findings(findings))

    st.divider()
    st.subheader("AI Report")
    with st.spinner("The AI agent is analysing the form..."):
        try:
            report = run_check(api_key, text, format_findings(findings), form_hint)
        except Exception as e:
            st.error(f"AI analysis failed: {e}")
            st.stop()

    first_line = report.strip().splitlines()[0].upper() if report.strip() else ""
    if "NO ERRORS" in first_line:
        st.success("No errors found")
    elif "ERRORS FOUND" in first_line:
        st.error("Errors found")
    else:
        st.warning("Result unclear")
    st.markdown(report)

    # ---- Save results as JSON + offer downloads ------------------------------
    result = {
        "file": uploaded.name,
        "time": datetime.now().isoformat(timespec="seconds"),
        "rule_findings": findings,
        "report": report,
    }
    try:
        Path("results").mkdir(exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        Path(f"results/result_{stamp}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    except OSError:
        pass  # cloud disk is temporary; downloads below are the reliable option

    c1, c2 = st.columns(2)
    c1.download_button("Download report (.md)", report, file_name="report.md")
    c2.download_button("Download results (.json)", json.dumps(result, indent=2), file_name="result.json")
