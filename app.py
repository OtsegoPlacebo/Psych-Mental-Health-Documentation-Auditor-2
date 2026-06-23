import streamlit as st
import pandas as pd
from datetime import datetime

st.set_page_config(
    page_title="Psych Mental Health Documentation Auditor",
    page_icon="🧠",
    layout="wide"
)

# -----------------------------
# Rule libraries / review agents
# -----------------------------
REQUIRED_ELEMENTS = {
    "Counseling / Therapy Progress Note": [
        "client name", "date of service", "provider name", "session type",
        "presenting problem", "intervention", "client response", "progress",
        "plan", "signature"
    ],
    "Psychiatric Evaluation": [
        "client name", "date of service", "chief complaint", "history of present illness",
        "mental status exam", "risk assessment", "diagnosis", "treatment plan",
        "medications", "signature"
    ],
    "Treatment Plan": [
        "client name", "diagnosis", "goals", "objectives", "interventions",
        "frequency", "target date", "provider signature", "client participation"
    ],
    "Discharge Summary": [
        "client name", "admission date", "discharge date", "reason for discharge",
        "diagnosis", "progress made", "medications", "aftercare plan", "referrals", "signature"
    ]
}

RISK_TERMS = [
    "suicidal", "suicide", "homicidal", "self-harm", "self harm", "abuse", "neglect",
    "psychosis", "hallucination", "delusion", "mania", "overdose", "domestic violence"
]

MSE_TERMS = [
    "appearance", "behavior", "mood", "affect", "speech", "thought process",
    "thought content", "orientation", "memory", "insight", "judgment"
]

COMPLIANCE_TERMS = [
    "signed", "signature", "date", "time", "diagnosis", "plan", "medical necessity",
    "client consent", "confidentiality", "hipaa"
]


def normalize(text: str) -> str:
    return text.lower().strip()


def contains_any(text: str, terms: list[str]) -> list[str]:
    lower = normalize(text)
    return [term for term in terms if term in lower]


def missing_required_elements(note_text: str, note_type: str) -> list[str]:
    lower = normalize(note_text)
    missing = []
    for element in REQUIRED_ELEMENTS[note_type]:
        if element not in lower:
            missing.append(element)
    return missing


def documentation_agent(note_text: str, note_type: str) -> dict:
    missing = missing_required_elements(note_text, note_type)
    score = max(0, 100 - len(missing) * 8)
    return {
        "Agent": "Documentation Completeness",
        "Score": score,
        "Findings": "Missing: " + ", ".join(missing) if missing else "Required documentation elements appear present.",
        "Recommendation": "Add missing sections clearly using headings." if missing else "No major completeness gaps found."
    }


def clinical_quality_agent(note_text: str) -> dict:
    lower = normalize(note_text)
    has_intervention = "intervention" in lower or "cbt" in lower or "therapy" in lower or "counseling" in lower
    has_response = "response" in lower or "client reported" in lower or "patient reported" in lower
    has_progress = "progress" in lower or "improved" in lower or "worsened" in lower or "stable" in lower
    gaps = []
    if not has_intervention:
        gaps.append("specific intervention")
    if not has_response:
        gaps.append("client response")
    if not has_progress:
        gaps.append("progress toward goals")
    score = max(0, 100 - len(gaps) * 20)
    return {
        "Agent": "Clinical Quality",
        "Score": score,
        "Findings": "Needs clearer: " + ", ".join(gaps) if gaps else "Clinical quality indicators appear documented.",
        "Recommendation": "Connect symptoms, interventions, response, and plan to show medical necessity." if gaps else "Clinical quality looks acceptable."
    }


def risk_agent(note_text: str) -> dict:
    found_risk = contains_any(note_text, RISK_TERMS)
    lower = normalize(note_text)
    has_risk_assessment = "risk assessment" in lower or "denies si" in lower or "denies suicidal" in lower or "safety plan" in lower
    if found_risk and not has_risk_assessment:
        score = 45
        finding = "Risk-related terms found without a clear risk assessment: " + ", ".join(found_risk)
        rec = "Document SI/HI assessment, protective factors, safety plan, crisis resources, and level of care decision."
    elif found_risk and has_risk_assessment:
        score = 80
        finding = "Risk terms found and some risk assessment language appears present."
        rec = "Make sure severity, intent, plan, means, protective factors, and follow-up are clearly documented."
    else:
        score = 90
        finding = "No major risk terms detected."
        rec = "Still document routine SI/HI screening when clinically appropriate."
    return {"Agent": "Risk / Safety", "Score": score, "Findings": finding, "Recommendation": rec}


def mse_agent(note_text: str) -> dict:
    found = contains_any(note_text, MSE_TERMS)
    missing_count = max(0, 6 - len(found))
    score = max(0, 100 - missing_count * 10)
    return {
        "Agent": "Mental Status Exam",
        "Score": score,
        "Findings": f"MSE terms detected: {', '.join(found) if found else 'none detected' }.",
        "Recommendation": "Include mood, affect, behavior, speech, thought process/content, orientation, insight, and judgment when required."
    }


def compliance_agent(note_text: str) -> dict:
    found = contains_any(note_text, COMPLIANCE_TERMS)
    lower = normalize(note_text)
    issues = []
    if "signature" not in lower and "signed" not in lower:
        issues.append("missing signature/authentication language")
    if "diagnosis" not in lower:
        issues.append("diagnosis not clearly documented")
    if "plan" not in lower:
        issues.append("plan not clearly documented")
    if "medical necessity" not in lower:
        issues.append("medical necessity not explicitly supported")
    score = max(0, 100 - len(issues) * 15)
    return {
        "Agent": "Compliance / Audit Readiness",
        "Score": score,
        "Findings": "Potential issues: " + "; ".join(issues) if issues else "Basic compliance markers appear present.",
        "Recommendation": "Use clear audit-friendly headings and link services to diagnosis, symptoms, functional impairment, and plan."
    }


def run_swarmachine_review(note_text: str, note_type: str) -> pd.DataFrame:
    agents = [
        documentation_agent(note_text, note_type),
        clinical_quality_agent(note_text),
        risk_agent(note_text),
        mse_agent(note_text),
        compliance_agent(note_text)
    ]
    return pd.DataFrame(agents)


def overall_rating(avg_score: float) -> str:
    if avg_score >= 85:
        return "Low concern"
    if avg_score >= 70:
        return "Moderate concern"
    return "High concern"


# -----------------------------
# Streamlit UI
# -----------------------------
st.title("🧠 Psych Mental Health Documentation Auditor")
st.caption("AI-style Swarmachine review workflow for counseling, psychologist, and psychiatric mental health documentation.")

with st.sidebar:
    st.header("Audit Settings")
    note_type = st.selectbox("Select note type", list(REQUIRED_ELEMENTS.keys()))
    show_sample = st.checkbox("Use sample note", value=True)
    st.warning("Educational/demo tool only. Do not enter real patient identifiers or PHI.")

sample_note = """
Client Name: Sample Client
Date of Service: 06/22/2026
Provider Name: Jane Doe, LPC
Session Type: Individual therapy
Diagnosis: F41.1 Generalized Anxiety Disorder
Presenting Problem: Client reports increased anxiety and difficulty sleeping.
Intervention: CBT techniques were used to challenge automatic thoughts and practice grounding skills.
Client Response: Client was engaged and reported the breathing exercise helped reduce anxiety.
Progress: Symptoms are stable with mild improvement in coping skills.
Risk Assessment: Client denies suicidal ideation and homicidal ideation. No safety concerns reported.
Mental Status Exam: Appearance appropriate, behavior cooperative, mood anxious, affect congruent, speech normal, thought process logical, orientation intact, insight fair, judgment fair.
Plan: Continue weekly therapy and practice grounding exercises daily.
Signature: Jane Doe, LPC
"""

note_text = st.text_area(
    "Paste documentation note here",
    value=sample_note if show_sample else "",
    height=350
)

if st.button("Run Swarmachine Audit", type="primary"):
    if not note_text.strip():
        st.error("Please paste a note before running the audit.")
    else:
        results = run_swarmachine_review(note_text, note_type)
        avg = round(results["Score"].mean(), 1)
        rating = overall_rating(avg)

        col1, col2, col3 = st.columns(3)
        col1.metric("Overall Score", f"{avg}/100")
        col2.metric("Audit Rating", rating)
        col3.metric("Agents Used", len(results))

        st.subheader("Agent Findings")
        st.dataframe(results, use_container_width=True)

        st.subheader("Priority Recommendations")
        for _, row in results.sort_values("Score").iterrows():
            st.write(f"**{row['Agent']}** — {row['Recommendation']}")

        csv = results.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download Audit Results as CSV",
            csv,
            file_name=f"psych_documentation_audit_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
            mime="text/csv"
        )

st.divider()
st.caption("This tool supports documentation education and quality review. It does not replace professional coding, compliance, legal, or clinical judgment.")
