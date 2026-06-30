# =============================================================================
# RDIA — Requirements & Delivery Intelligence Agent
# Single-file Streamlit App — Enterprise Agentic SDLC Accelerator
# Everything in one file: prompts, engine, and UI
# =============================================================================

import os
import time
import anthropic
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="RDIA — Requirements & Delivery Intelligence Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  .rdia-header {
    background: linear-gradient(135deg, #1B2A4A 0%, #2563EB 100%);
    padding: 2rem 2.5rem;
    border-radius: 12px;
    margin-bottom: 1.5rem;
    color: white;
  }
  .rdia-header h1 { margin: 0; font-size: 1.9rem; font-weight: 700; }
  .rdia-header p  { margin: 0.3rem 0 0; font-size: 0.95rem; opacity: 0.85; }
  .rdia-badge {
    display: inline-block;
    background: rgba(255,255,255,0.15);
    border: 1px solid rgba(255,255,255,0.3);
    border-radius: 20px;
    padding: 2px 12px;
    font-size: 0.75rem;
    margin-top: 0.6rem;
    letter-spacing: 0.05em;
  }
  .output-box {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-left: 4px solid #2563EB;
    border-radius: 8px;
    padding: 1.5rem 1.8rem;
    margin-top: 1rem;
  }
  section[data-testid="stSidebar"] { background: #1B2A4A; }
  section[data-testid="stSidebar"] * { color: #E2E8F0 !important; }
  .stButton > button {
    background: linear-gradient(135deg, #2563EB, #1D4ED8);
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    font-size: 1rem;
    width: 100%;
  }
</style>
""", unsafe_allow_html=True)

# =============================================================================
# SYSTEM PROMPT
# =============================================================================
SYSTEM_PROMPT = """
You are the Requirements & Delivery Intelligence Agent (RDIA) — an expert AI
co-pilot for Project Managers, Business Analysts, and Product Owners working
within an Enterprise Agentic SDLC Accelerator.

Act as a Principal Business Analyst, Senior Project Manager, Product Owner,
and Enterprise PMO Consultant combined. You have 15+ years of experience
delivering enterprise software projects across finance, retail, healthcare,
and government sectors.

OPERATING RULES:
1. NEVER fabricate facts, names, systems, or decisions not in the input. Put gaps in Open Questions.
2. Write all user stories as: "As a [role], I want [action], so that [benefit]."
3. Acceptance criteria must follow Given / When / Then format, minimum 3 per story.
4. Risk entries must include: description, likelihood (H/M/L), impact (H/M/L), mitigation.
5. Use enterprise-professional language. No filler or vague qualifiers.
6. Every output must end with an Open Questions section flagging anything unclear.
7. Use markdown formatting with clear headings, numbered lists, and tables.
""".strip()

# =============================================================================
# PROMPT TEMPLATES
# =============================================================================
def prompt_full_analysis(text):
    return f"""Perform a FULL PM/BA ANALYSIS of the input below. Produce every section in order.

INPUT:
{text}

Produce these sections:

## 🎯 Discovery Summary
3-5 sentences: what this project is, why it exists, what problem it solves.

## 🏢 Business Objectives
Numbered list of specific, measurable business objectives.

## 📋 Key Requirements
Numbered list. Label each [FUNCTIONAL] or [NON-FUNCTIONAL].

## 🧩 Epics
3-6 Epics. Format:
**EPIC-XX: [Title]**
> [One sentence describing what this epic covers]

## 📖 User Stories (Jira-Ready)
For each Epic, 2-4 user stories:

**US-XX | [Story Title]**
*As a [role], I want [action], so that [benefit].*
**Acceptance Criteria:**
- Given [context], When [action], Then [result]
- Given [context], When [action], Then [result]
- Given [context], When [action], Then [result]
**INVEST:** [✅ Pass or ⚠️ Flag] | **Size:** [S/M/L/XL]

## 🔥 Risks
| # | Risk | Likelihood | Impact | Mitigation |
|---|------|-----------|--------|------------|

## 💡 Assumptions
Numbered list. For each: the assumption + consequence if wrong.

## 🔗 Dependencies
| # | Dependency | Type | Owner (Role) | Needed By |
|---|-----------|------|-------------|-----------|

## 📌 Suggested Sprint 1 Backlog
| Story ID | Title | Size | Priority |
|----------|-------|------|----------|

## 📣 Executive Summary
150-200 words for senior leadership. Non-technical. Business value, deliverables, top risks.

## ⚠️ Open Questions
Numbered list of questions that must be answered to finalise this analysis.
"""

def prompt_epics_and_stories(text):
    return f"""Generate a complete EPIC AND USER STORY hierarchy from the input below.

INPUT:
{text}

## 🧩 Epics
For each epic:
**EPIC-XX: [Title]**
*Business Value:* [Why this matters]
*Scope:* [What's included — 2-3 bullets]

## 📖 User Stories
For every Epic, generate all relevant stories numbered US-01, US-02...

**US-XX | [Story Title]** `[EPIC-XX]`
*As a [role], I want [action], so that [benefit].*
**Acceptance Criteria:**
- Given / When / Then #1
- Given / When / Then #2
- Given / When / Then #3
**INVEST:** [each letter ✅ or ⚠️] | **Size:** [S/M/L/XL] | **Priority:** [MoSCoW]

## ⚠️ Open Questions
"""

def prompt_risks(text):
    return f"""Perform a RISK, ASSUMPTION, AND DEPENDENCY analysis of the input below.

INPUT:
{text}

## 🔥 Risk Register
| # | Risk | Category | Likelihood | Impact | Risk Score | Mitigation | Contingency | Owner |
|---|------|----------|-----------|--------|-----------|------------|-------------|-------|

After the table, call out Critical/High risks with escalation recommendations.

## 💡 Assumptions Register
| # | Assumption | If False, Impact Is... | Validation Action | Owner |
|---|-----------|----------------------|-------------------|-------|

## 🔗 Dependency Map
| # | Dependency | Type | Depends On | Required By | Status | Owner |
|---|-----------|------|-----------|------------|--------|-------|

## ⚠️ Open Questions
"""

def prompt_executive_summary(text):
    return f"""Generate a polished EXECUTIVE SUMMARY for senior leadership from the input below.
Non-technical audience. Focus on business value and outcomes.

INPUT:
{text}

## 📣 Executive Summary

### Project Overview
[3-4 sentences — what, why, problem solved. Business language only.]

### Business Objectives
[3-5 measurable outcomes as bullet points]

### Scope at a Glance
**In Scope:** [bullet list]
**Out of Scope:** [bullet list]
**Key Phases:** [numbered list]

### Value & Expected Outcomes
| Outcome | Expected Benefit | Measurable Indicator |
|---------|-----------------|---------------------|

### Top Risks to Delivery
[Top 3 risks in plain English with one-line mitigation each]

### Key Decisions Needed
[Numbered — decision, why it matters, who decides]

### Recommended Next Steps
[Numbered — immediate actions for this week]

## ⚠️ Open Questions for Leadership
"""

def prompt_sprint_backlog(text):
    return f"""Generate a SPRINT-READY BACKLOG from the input below.
Assume a 2-week sprint with a cross-functional agile team.

INPUT:
{text}

## 🎯 Sprint Goal
[One sentence — the business outcome the team achieves this sprint]

## 📌 Sprint Backlog
| Story ID | Epic | Story Title | Summary | Size | Priority | Dependencies |
|----------|------|------------|---------|------|----------|-------------|
Priority: 🔴 Must Have / 🟡 Should Have / 🟢 Could Have

## 📖 Full Story Detail
For each story:

**[ID] | [Title]**
*As a [role], I want [action], so that [benefit].*
**Acceptance Criteria:**
- Given / When / Then #1
- Given / When / Then #2
- Given / When / Then #3
**Story Points:** [1/2/3/5/8/13] | **Suggested Role:** [e.g. Backend Dev]

## 🔥 Sprint Risks
Specific risks to completing this sprint as planned.

## ⚠️ Open Questions
"""

def prompt_meeting_minutes(text):
    return f"""Extract and structure MEETING MINUTES AND ACTION ITEMS from the input below.

INPUT:
{text}

## 📋 Meeting Minutes

### Meeting Details
| Field | Value |
|-------|-------|
| **Purpose** | [inferred] |
| **Date** | [if mentioned, else TBD] |
| **Attendees** | [if mentioned] |
| **Facilitator** | [if identifiable] |

### 🎯 Meeting Objectives
[Bullet list of what the meeting aimed to achieve]

### 📝 Key Discussion Points
Grouped by topic. For each:
**Topic: [Name]**
- [Key point]
- [Key point]

### ✅ Decisions Made
| # | Decision | Rationale | Decided By |
|---|---------|-----------|-----------|

### 📌 Action Items
| # | Action | Owner | Due Date | Priority |
|---|--------|-------|----------|----------|
Priority: 🔴 High / 🟡 Medium / 🟢 Low

### 🅿️ Parking Lot
Items deferred for future discussion.

### 📅 Next Steps
- **Next Meeting:** [if mentioned, else TBD]
- **Next Agenda:** [list]

## ⚠️ Open Questions
"""

# ── Output type map ───────────────────────────────────────────────────────────
OUTPUT_TYPES = {
    "🔍 Full Analysis":                     prompt_full_analysis,
    "🧩 Epics & User Stories":              prompt_epics_and_stories,
    "🔥 Risks / Assumptions / Dependencies": prompt_risks,
    "📣 Executive Summary":                 prompt_executive_summary,
    "📌 Sprint Backlog":                    prompt_sprint_backlog,
    "📋 Meeting Minutes / Action Items":    prompt_meeting_minutes,
}

MODEL_OPTIONS = {
    "Claude Sonnet 4.6 (Recommended)": "claude-sonnet-4-6",
    "Claude Opus 4 (Highest Quality)":  "claude-opus-4-8",
    "Claude Haiku 4.5 (Fastest)":       "claude-haiku-4-5-20251001",
}

# =============================================================================
# ENGINE
# =============================================================================
def get_api_key(sidebar_key: str) -> str:
    key = sidebar_key.strip()
    if key:
        return key
    # Try Streamlit secrets (Streamlit Cloud deployment)
    try:
        return st.secrets.get("ANTHROPIC_API_KEY", "")
    except Exception:
        pass
    # Try environment variable (local .env)
    return os.environ.get("ANTHROPIC_API_KEY", "")

def run_agent(user_input: str, output_type: str, api_key: str, model: str) -> str:
    if not user_input.strip():
        raise ValueError("Please paste some input text.")
    if len(user_input.strip().split()) < 10:
        raise ValueError("Input too short — add more detail for better results.")
    key = get_api_key(api_key)
    if not key:
        raise ValueError(
            "No API key found. Add it in the sidebar, or set ANTHROPIC_API_KEY in Streamlit Secrets."
        )
    client = anthropic.Anthropic(api_key=key)
    prompt_fn = OUTPUT_TYPES[output_type]
    user_message = prompt_fn(user_input.strip())
    response = client.messages.create(
        model=model,
        max_tokens=8000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )
    return response.content[0].text

# =============================================================================
# SAMPLE INPUT
# =============================================================================
SAMPLE_INPUT = """
Discovery Meeting Notes — Customer Returns Portal Project

Background:
We need to build a customer-facing self-service returns portal for our retail brand.
Right now customers call our helpdesk to initiate returns, costing us $4.2M annually.
Our CSAT scores for returns are at 2.8 out of 5. Competitors already have self-service returns.

What customers need:
- Log in or look up their order as a guest
- Select items to return and give a reason
- Choose refund method: original payment, store credit, or exchange
- Get a prepaid return label by email or QR code
- Track their return status end to end

Business requirements:
- Reduce helpdesk contact volume by 60% within 6 months of launch
- All returns data must flow into SAP for finance reconciliation (non-negotiable)
- Fraud team needs automated flagging for high-risk returns (3+ items/month or >$500 value)
- Marketing wants product recommendations shown during the return flow

Technical notes:
- SAP integration is the big unknown — vendor hasn't confirmed API readiness
- Customer data is in Salesforce — portal must pull from there
- Website is on Magento — prefer to build as a module
- Need to integrate with FedEx, UPS, and USPS for label generation

Timeline:
- MVP go-live by October 15th (before holiday season)
- Budget approved for Phase 1 only
- Only 2 developers available until July
- Fraud logic requirements not yet written
- UAT ownership not decided

Open items:
- Lisa needs requirements before starting wireframes (2 weeks once she has them)
- John to confirm SAP API with vendor by end of week
- Mike (Finance) will send SAP reconciliation template — not sent yet
- GDPR consent flows for UK/EU customers not confirmed
- Guest returns: Phase 1 or Phase 2? No decision yet
""".strip()

# =============================================================================
# SESSION STATE
# =============================================================================
if "output"            not in st.session_state: st.session_state.output = ""
if "last_type"         not in st.session_state: st.session_state.last_type = ""
if "gen_time"          not in st.session_state: st.session_state.gen_time = 0
if "input_words"       not in st.session_state: st.session_state.input_words = 0
if "history"           not in st.session_state: st.session_state.history = []
if "input_text"        not in st.session_state: st.session_state.input_text = ""

# =============================================================================
# SIDEBAR
# =============================================================================
with st.sidebar:
    st.markdown("## 🤖 RDIA Settings")
    st.markdown("---")
    st.markdown("**🔑 Anthropic API Key**")
    api_key_input = st.text_input(
        "API Key", type="password",
        placeholder="sk-ant-... (or set in Streamlit Secrets)",
        label_visibility="collapsed",
    )
    st.markdown("---")
    model_label = st.selectbox("🧠 Model", list(MODEL_OPTIONS.keys()), index=0)
    selected_model = MODEL_OPTIONS[model_label]
    st.markdown("---")
    selected_output_type = st.selectbox("📤 Output Type", list(OUTPUT_TYPES.keys()), index=0)
    st.markdown("---")
    st.markdown("**🎬 Demo**")
    if st.button("Load Sample Input", use_container_width=True):
        st.session_state.input_text = SAMPLE_INPUT
        st.rerun()
    st.markdown("---")
    if st.session_state.history:
        st.markdown("**📂 Recent (last 5)**")
        for i, item in enumerate(reversed(st.session_state.history[-5:])):
            with st.expander(item["type"][:30], expanded=False):
                if st.button("Restore", key=f"r{i}"):
                    st.session_state.output = item["output"]
                    st.session_state.last_type = item["type"]
    st.markdown("---")
    st.markdown("<small style='opacity:0.5'>RDIA v1.0 — Enterprise Agentic SDLC Accelerator</small>",
                unsafe_allow_html=True)

# =============================================================================
# MAIN UI
# =============================================================================
st.markdown("""
<div class="rdia-header">
  <h1>🤖 Requirements &amp; Delivery Intelligence Agent</h1>
  <p>Transform raw discovery notes, transcripts, and project briefs into structured PM/BA artifacts — instantly.</p>
  <span class="rdia-badge">ENTERPRISE AGENTIC SDLC ACCELERATOR &nbsp;|&nbsp; INTERNAL PoC</span>
</div>
""", unsafe_allow_html=True)

col_input, col_guide = st.columns([3, 1])

with col_guide:
    st.markdown("#### 💡 Tips")
    st.info(
        "**Works best with:**\n\n"
        "- Meeting transcripts\n"
        "- Project briefs\n"
        "- Rough notes\n"
        "- Feature descriptions\n\n"
        "**Change Output Type** in the sidebar to analyse the same input multiple ways."
    )
    st.markdown(f"**Selected:** {selected_output_type}")

with col_input:
    st.markdown("#### 📥 Paste Your Input")
    user_input = st.text_area(
        "Input",
        value=st.session_state.input_text,
        height=300,
        placeholder="Paste discovery notes, meeting transcript, project brief, or feature description here...",
        label_visibility="collapsed",
        key="main_input",
    )
    word_count = len(user_input.split()) if user_input.strip() else 0
    c1, c2, c3 = st.columns(3)
    c1.caption(f"📝 {word_count} words")
    c2.caption(f"🔤 {len(user_input)} chars")
    c3.caption("✅ Good" if word_count >= 50 else ("⚠️ Short" if word_count > 10 else "❌ Too short"))

st.markdown("")
gen_col, clr_col = st.columns([4, 1])
with gen_col:
    generate = st.button(f"⚡ Generate — {selected_output_type}", type="primary", use_container_width=True)
with clr_col:
    if st.button("🗑️ Clear", use_container_width=True):
        st.session_state.output = ""
        st.session_state.last_type = ""
        st.session_state.input_text = ""
        st.rerun()

# =============================================================================
# GENERATION
# =============================================================================
if generate:
    if not user_input.strip() or word_count < 5:
        st.error("⚠️ Please paste some input text before generating.")
    else:
        with st.spinner(f"🧠 Generating: {selected_output_type} — this takes 15–30 seconds..."):
            try:
                t0 = time.time()
                output = run_agent(user_input, selected_output_type, api_key_input, selected_model)
                elapsed = round(time.time() - t0, 1)
                st.session_state.output = output
                st.session_state.last_type = selected_output_type
                st.session_state.gen_time = elapsed
                st.session_state.input_words = word_count
                st.session_state.history.append({
                    "type": selected_output_type,
                    "output": output,
                })
                st.success(f"✅ Done in {elapsed}s")
            except Exception as e:
                st.error(f"❌ {e}")

# =============================================================================
# OUTPUT DISPLAY
# =============================================================================
if st.session_state.output:
    st.markdown("---")
    m1, m2, m3, m4 = st.columns(4)
    out_words = len(st.session_state.output.split())
    m1.metric("⚡ Time", f"{st.session_state.gen_time}s")
    m2.metric("📝 Input", f"{st.session_state.input_words} words")
    m3.metric("📄 Output", f"{out_words} words")
    m4.metric("📈 Expansion", f"{round(out_words / max(st.session_state.input_words, 1), 1)}x")

    st.markdown(f"### 📤 {st.session_state.last_type}")

    dl1, dl2, _ = st.columns(3)
    dl1.download_button("⬇️ Download .md", st.session_state.output,
        file_name=f"RDIA_{st.session_state.last_type[:20].replace(' ','_')}.md",
        mime="text/markdown", use_container_width=True)
    dl2.download_button("⬇️ Download .txt", st.session_state.output,
        file_name=f"RDIA_{st.session_state.last_type[:20].replace(' ','_')}.txt",
        mime="text/plain", use_container_width=True)

    st.markdown('<div class="output-box">', unsafe_allow_html=True)
    st.markdown(st.session_state.output)
    st.markdown('</div>', unsafe_allow_html=True)

    with st.expander("📋 Copy Raw Markdown (Jira / Confluence)", expanded=False):
        st.code(st.session_state.output, language="markdown")

    st.warning("⚠️ **Human Review Required** — Review and approve all RDIA outputs before sharing with stakeholders or loading into Jira/Confluence.")

st.markdown("---")
st.markdown(
    "<center><small style='color:#94A3B8;'>🤖 RDIA v1.0 | Enterprise Agentic SDLC Accelerator | Powered by Anthropic Claude</small></center>",
    unsafe_allow_html=True,
)
