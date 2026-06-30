# =============================================================================
# RDIA — Requirements & Delivery Intelligence Agent
# TRUE AGENTIC VERSION v2.0 — Uses Claude tool_use API
# Claude autonomously decides which tools to call and chains them together.
# =============================================================================

import os
import time
import anthropic
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="RDIA Agent — Enterprise SDLC Accelerator",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
  .rdia-header {
    background: linear-gradient(135deg, #1B2A4A 0%, #2563EB 100%);
    padding: 2rem 2.5rem; border-radius: 12px; margin-bottom: 1.5rem; color: white;
  }
  .rdia-header h1 { margin: 0; font-size: 1.7rem; font-weight: 700; }
  .rdia-header p  { margin: 0.3rem 0 0; font-size: 0.88rem; opacity: 0.85; }
  .rdia-badge {
    display: inline-block; background: rgba(255,255,255,0.15);
    border: 1px solid rgba(255,255,255,0.3); border-radius: 20px;
    padding: 2px 12px; font-size: 0.72rem; margin-top: 0.6rem;
  }
  .agent-badge {
    background: #10B981; border-radius: 20px; padding: 2px 12px;
    font-size: 0.72rem; font-weight: 700; color: white; margin-left: 8px;
  }
  .tool-card {
    border-left: 4px solid #10B981; border-radius: 6px;
    padding: 0.5rem 1rem; margin: 0.25rem 0; font-size: 0.85rem;
    background: #F0FDF4; border: 1px solid #BBF7D0;
  }
  .output-box {
    background: #F8FAFC; border: 1px solid #E2E8F0;
    border-left: 4px solid #2563EB; border-radius: 8px;
    padding: 1.5rem 1.8rem; margin-top: 1rem;
  }
  section[data-testid="stSidebar"] { background: #1B2A4A; }
  section[data-testid="stSidebar"] * { color: #E2E8F0 !important; }
  .stButton > button {
    background: linear-gradient(135deg, #2563EB, #1D4ED8);
    color: white; border: none; border-radius: 8px;
    font-weight: 600; font-size: 1rem; width: 100%;
  }
</style>
""", unsafe_allow_html=True)

# =============================================================================
# SYSTEM PROMPT
# =============================================================================
SYSTEM_PROMPT = """
You are the Requirements & Delivery Intelligence Agent (RDIA) — an autonomous AI agent
for Project Managers, Business Analysts, and Product Owners.

You have specialist tools. When given input, you must:
1. ANALYSE the input to understand the project type
2. DECIDE which tools to call and in what order
3. CALL each tool with the right inputs extracted from the original text
4. SYNTHESISE all tool results into a final coherent report

TOOL ORDER for full analysis:
extract_project_context → generate_epics_and_stories → identify_risks_and_dependencies → build_sprint_backlog → generate_executive_summary

For meeting notes: extract_meeting_minutes only.

RULES:
- Always call extract_project_context first for any project input
- Never fabricate information not in the input — put gaps in Open Questions
- User stories: "As a [role], I want [action], so that [benefit]"
- Acceptance criteria: Given/When/Then format, min 3 per story
- Every risk needs likelihood (H/M/L), impact (H/M/L), and mitigation
- End every output with Open Questions for missing information
- Use enterprise-professional language throughout
""".strip()

# =============================================================================
# TOOLS
# =============================================================================
TOOLS = [
    {
        "name": "extract_project_context",
        "description": "Extracts and structures core project context: objectives, stakeholders, scope, constraints, timeline, requirements. Call this FIRST.",
        "input_schema": {
            "type": "object",
            "properties": {
                "raw_input": {"type": "string", "description": "The full raw project input text"},
                "project_type": {"type": "string", "description": "Project type inferred from input e.g. Web Portal, Mobile App, Integration"}
            },
            "required": ["raw_input", "project_type"]
        }
    },
    {
        "name": "generate_epics_and_stories",
        "description": "Generates INVEST-compliant Epics and User Stories with Acceptance Criteria in Given/When/Then format.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_context": {"type": "string", "description": "Structured project context from extract_project_context"},
                "stakeholders": {"type": "string", "description": "Stakeholders and their roles"}
            },
            "required": ["project_context", "stakeholders"]
        }
    },
    {
        "name": "identify_risks_and_dependencies",
        "description": "Identifies risks with H/M/L scoring, assumptions register, and dependency map.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_context": {"type": "string", "description": "Structured project context"},
                "known_issues": {"type": "string", "description": "Issues, blockers, or concerns from the input"}
            },
            "required": ["project_context", "known_issues"]
        }
    },
    {
        "name": "build_sprint_backlog",
        "description": "Creates a prioritised Sprint 1 backlog with story points, MoSCoW priority, sprint goal, and DoD.",
        "input_schema": {
            "type": "object",
            "properties": {
                "epics_and_stories": {"type": "string", "description": "Generated epics and stories"},
                "constraints": {"type": "string", "description": "Timeline, team size, budget constraints"}
            },
            "required": ["epics_and_stories", "constraints"]
        }
    },
    {
        "name": "generate_executive_summary",
        "description": "Writes a concise non-technical executive summary for senior leadership.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_context": {"type": "string", "description": "Full project context"},
                "risks": {"type": "string", "description": "Top risks identified"},
                "business_objectives": {"type": "string", "description": "Core business objectives"}
            },
            "required": ["project_context", "risks", "business_objectives"]
        }
    },
    {
        "name": "extract_meeting_minutes",
        "description": "Extracts structured meeting minutes: decisions, action items with owners/due dates, parking lot, open questions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "transcript": {"type": "string", "description": "Raw meeting transcript or notes"},
                "meeting_purpose": {"type": "string", "description": "Meeting purpose inferred from content"}
            },
            "required": ["transcript", "meeting_purpose"]
        }
    }
]

# =============================================================================
# TOOL EXECUTION
# =============================================================================
TOOL_PROMPTS = {
    "extract_project_context": lambda a: f"""Extract and structure the core project context.

## 🎯 Project Overview
Name, type, 3-sentence description of what is being built and why.

## 🏢 Business Objectives
Numbered list of specific measurable objectives.

## 👥 Stakeholders
| Role | Name | Key Concerns |
|------|------|-------------|

## 📋 Key Requirements
Numbered list labelled [FUNCTIONAL] or [NON-FUNCTIONAL].

## 🔒 Constraints
Timeline, budget, team size, technical constraints.

## 📌 Scope
**In Scope:** bullet list | **Out of Scope:** bullet list

## ⚠️ Open Questions
What's missing that must be answered before proceeding?

Input: {a['raw_input']}
Project Type: {a['project_type']}""",

    "generate_epics_and_stories": lambda a: f"""Generate a complete Epic and User Story hierarchy.

## 🧩 Epics
**EPIC-XX: [Title]**
> [One sentence — what this covers and why]

## 📖 User Stories
For each Epic, 2-4 stories:

**US-XX | [Title]** `[EPIC-XX]`
*As a [role], I want [action], so that [benefit].*
**Acceptance Criteria:**
- Given [context], When [action], Then [result]
- Given [context], When [action], Then [result]
- Given [context], When [action], Then [result]
**INVEST:** [each letter ✅ or ⚠️] | **Size:** S/M/L/XL | **Priority:** MoSCoW

Context: {a['project_context']}
Stakeholders: {a['stakeholders']}""",

    "identify_risks_and_dependencies": lambda a: f"""Identify all risks, assumptions, and dependencies.

## 🔥 Risk Register
| # | Risk | Category | Likelihood | Impact | Score | Mitigation | Owner |
|---|------|----------|-----------|--------|-------|------------|-------|

**Critical/High Risk Callouts:**
[Call out any H-H or H-M risks with escalation recommendation]

## 💡 Assumptions
| # | Assumption | If Wrong, Impact Is | Validation Action |
|---|-----------|--------------------|--------------------|

## 🔗 Dependencies
| # | Dependency | Type | Depends On | Needed By | Status |
|---|-----------|------|-----------|-----------|--------|

## ⚠️ Open Questions
Context: {a['project_context']}
Known Issues: {a['known_issues']}""",

    "build_sprint_backlog": lambda a: f"""Build a Sprint 1 backlog.

## 🎯 Sprint Goal
[One sentence business outcome]

## 📌 Sprint Backlog
| ID | Story Title | Epic | Size | Points | Priority |
|----|------------|------|------|--------|----------|
🔴 Must Have / 🟡 Should Have / 🟢 Could Have

## ✅ Definition of Done
Checklist for this project type.

## ⚠️ Sprint Risks
Top 3 risks to completing this sprint.

Stories: {a['epics_and_stories']}
Constraints: {a['constraints']}""",

    "generate_executive_summary": lambda a: f"""Write an executive summary for senior leadership. Non-technical. 200 words max.

## 📣 Executive Summary

### What & Why
[2-3 sentences]

### Business Value
| Outcome | Benefit | Success Measure |
|---------|---------|----------------|

### Top 3 Risks
[Plain English — one mitigation per risk]

### Decisions Needed from Leadership
[Numbered list]

### Recommended Next Steps This Week
[Numbered list]

Context: {a['project_context']}
Risks: {a['risks']}
Objectives: {a['business_objectives']}""",

    "extract_meeting_minutes": lambda a: f"""Extract structured meeting minutes.

## 📋 Meeting Details
| Field | Value |
|-------|-------|
| Purpose | {a['meeting_purpose']} |
| Date | [if mentioned] |
| Attendees | [if mentioned] |

## 📝 Key Discussion Points
[Grouped by topic]

## ✅ Decisions Made
| # | Decision | Rationale | Owner |
|---|---------|-----------|-------|

## 📌 Action Items
| # | Action | Owner | Due Date | Priority |
|---|--------|-------|----------|----------|
🔴 High / 🟡 Medium / 🟢 Low

## 🅿️ Parking Lot
[Deferred items]

## ⚠️ Open Questions
Transcript: {a['transcript']}"""
}

def execute_tool(name: str, inputs: dict, key: str) -> str:
    client = anthropic.Anthropic(api_key=key)
    prompt = TOOL_PROMPTS[name](inputs)
    r = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2500,
        system="You are a specialist PM/BA consultant. Produce structured enterprise-quality markdown. Never fabricate information not in the input.",
        messages=[{"role": "user", "content": prompt}],
    )
    return r.content[0].text

def get_api_key(sidebar_key: str) -> str:
    if sidebar_key.strip():
        return sidebar_key.strip()
    try:
        return st.secrets.get("ANTHROPIC_API_KEY", "")
    except Exception:
        pass
    return os.environ.get("ANTHROPIC_API_KEY", "")

def run_agent(user_input: str, key: str, mode: str):
    client = anthropic.Anthropic(api_key=key)
    tool_results = {}
    tool_log = []
    messages = [{"role": "user", "content": f"Agent Mode: {mode}\n\nAnalyse this input and run the appropriate tools:\n\n{user_input}"}]

    progress = st.empty()
    progress.markdown("🧠 **Agent is analysing your input and planning which tools to call...**")

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        tools=TOOLS,
        messages=messages,
    )

    iteration = 0
    tool_status = st.container()

    while response.stop_reason == "tool_use" and iteration < 8:
        iteration += 1
        tool_calls = [b for b in response.content if b.type == "tool_use"]
        tool_results_api = []

        for tc in tool_calls:
            with tool_status:
                st.markdown(f'<div class="tool-card">⚙️ Running: <b>{tc.name.replace("_", " ").title()}</b></div>', unsafe_allow_html=True)

            result = execute_tool(tc.name, tc.input, key)
            tool_results[tc.name] = result
            tool_log.append({"tool": tc.name, "result": result})
            tool_results_api.append({"type": "tool_result", "tool_use_id": tc.id, "content": result})

            with tool_status:
                st.markdown(f'<div class="tool-card">✅ Done: <b>{tc.name.replace("_", " ").title()}</b></div>', unsafe_allow_html=True)

        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results_api})

        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4000,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

    progress.empty()

    final = "".join(b.text for b in response.content if hasattr(b, "text"))
    if not final.strip() and tool_results:
        final = "\n\n---\n\n".join(
            f"## {k.replace('_',' ').title()}\n\n{v}" for k, v in tool_results.items()
        )
    return final, tool_log

# =============================================================================
# SAMPLE
# =============================================================================
SAMPLE_INPUT = """
Discovery Notes — Employee Onboarding Automation Platform

Our company hires 200-300 employees per quarter. Onboarding is completely manual:
HR sends 14 emails, IT manually creates accounts across 8 systems (Active Directory,
Slack, Jira, Salesforce, Workday, Office 365, VPN, GitHub). Average onboarding
takes 4.5 days. We lose $2,800 per hire in productivity.

We want a self-service portal where new hires complete everything before Day 1.
The system should auto-provision all accounts when an offer is accepted in Workday.

Requirements:
- HR: multi-country (UK, US, India), real-time dashboard, automated welcome pack
- IT: Active Directory as master, GitHub access needs manager approval, rollback needed
- Legal: Right to Work checks before access, 7-year document retention, GDPR, Sterling background check
- Finance: ADP payroll integration critical (errors last quarter), 60% cost reduction target in 12 months

Risks: Workday API unconfirmed, Sterling docs not reviewed, India compliance unclear,
ADP failed in previous project 2 years ago, no UX designer assigned yet.

Timeline: October 1st go-live. Phase 1 budget approved. 2 developers until July.
""".strip()

MODES = {
    "🤖 Full Agent Run": "Run all tools: context extraction, epics and stories, risks, sprint backlog, and executive summary.",
    "📖 Epics & Stories Only": "Extract context then generate epics and user stories only.",
    "🔥 Risks & Dependencies Only": "Extract context then identify risks and dependencies only.",
    "📣 Executive Summary Only": "Extract context then write executive summary only.",
    "📋 Meeting Minutes Only": "Extract structured meeting minutes from transcript.",
}

# Session state
for k, v in [("output",""),("tool_log",[]),("gen_time",0),("input_words",0),("last_mode",""),("input_text","")]:
    if k not in st.session_state:
        st.session_state[k] = v

# Sidebar
with st.sidebar:
    st.markdown("## 🤖 RDIA Agent v2")
    st.markdown("---")
    st.markdown("**🔑 API Key**")
    api_key_input = st.text_input("key", type="password", placeholder="sk-ant-...", label_visibility="collapsed")
    st.markdown("---")
    selected_mode = st.selectbox("🎯 Agent Mode", list(MODES.keys()), index=0)
    st.caption(MODES[selected_mode])
    st.markdown("---")
    if st.button("Load Sample Input", use_container_width=True):
        st.session_state.input_text = SAMPLE_INPUT
        st.rerun()
    if st.session_state.tool_log:
        st.markdown("---")
        st.markdown("**🔧 Tools Run**")
        for item in st.session_state.tool_log:
            st.caption(f"✅ {item['tool'].replace('_',' ').title()}")
    st.markdown("---")
    st.markdown("<small style='opacity:0.5'>RDIA Agent v2.0 | Agentic SDLC Accelerator</small>", unsafe_allow_html=True)

# Header
st.markdown("""
<div class="rdia-header">
  <h1>🤖 Requirements &amp; Delivery Intelligence Agent <span class="agent-badge">AGENTIC v2</span></h1>
  <p>Claude autonomously decides which tools to call, chains them, and synthesises your PM/BA artifacts.</p>
  <span class="rdia-badge">ENTERPRISE AGENTIC SDLC ACCELERATOR &nbsp;|&nbsp; TOOL-CALLING AGENT &nbsp;|&nbsp; INTERNAL PoC</span>
</div>
""", unsafe_allow_html=True)

col_input, col_guide = st.columns([3, 1])
with col_guide:
    st.markdown("#### 🤖 How It Works")
    st.info("**This is a real agent:**\n\n1. Claude reads your input\n2. Decides which tools to call\n3. Runs each tool in sequence\n4. Synthesises the final output\n\n**You don't choose — Claude decides.**\n\nWatch the tool log appear in real time.")
    st.markdown(f"**Mode:** {selected_mode}")

with col_input:
    st.markdown("#### 📥 Paste Your Input")
    user_input = st.text_area("input", value=st.session_state.input_text, height=300,
        placeholder="Paste discovery notes, meeting transcript, or project brief...",
        label_visibility="collapsed")
    wc = len(user_input.split()) if user_input.strip() else 0
    c1,c2,c3 = st.columns(3)
    c1.caption(f"📝 {wc} words")
    c2.caption(f"🔤 {len(user_input)} chars")
    c3.caption("✅ Good" if wc >= 30 else "⚠️ Add more detail")

st.markdown("")
gc, cc = st.columns([4,1])
with gc:
    generate = st.button(f"⚡ Run Agent — {selected_mode}", type="primary", use_container_width=True)
with cc:
    if st.button("🗑️ Clear", use_container_width=True):
        st.session_state.update({"output":"","tool_log":[],"input_text":""})
        st.rerun()

# Run agent
if generate:
    if not user_input.strip() or wc < 5:
        st.error("Please paste some input text.")
    else:
        key = get_api_key(api_key_input)
        if not key:
            st.error("🔑 No API key. Paste it in the sidebar or set ANTHROPIC_API_KEY in Streamlit Secrets.")
        else:
            try:
                t0 = time.time()
                output, tool_log = run_agent(user_input, key, selected_mode)
                elapsed = round(time.time()-t0, 1)
                st.session_state.update({"output":output,"tool_log":tool_log,"gen_time":elapsed,"input_words":wc,"last_mode":selected_mode})
                st.success(f"✅ Agent completed in {elapsed}s — {len(tool_log)} tools executed")
            except Exception as e:
                st.error(f"❌ {e}")

# Output
if st.session_state.output:
    st.markdown("---")
    m1,m2,m3,m4 = st.columns(4)
    ow = len(st.session_state.output.split())
    m1.metric("⚡ Time", f"{st.session_state.gen_time}s")
    m2.metric("🔧 Tools Used", len(st.session_state.tool_log))
    m3.metric("📄 Output", f"{ow} words")
    m4.metric("📈 Expansion", f"{round(ow/max(st.session_state.input_words,1),1)}x")

    st.markdown(f"### 📤 {st.session_state.last_mode}")

    if st.session_state.tool_log:
        with st.expander("🔧 Agent Tool Execution Log — see what Claude ran", expanded=False):
            for i, item in enumerate(st.session_state.tool_log, 1):
                st.markdown(f"**Step {i}: {item['tool'].replace('_',' ').title()}**")
                st.markdown(item["result"])
                st.markdown("---")

    d1,d2 = st.columns(2)
    d1.download_button("⬇️ Download .md", st.session_state.output, file_name="RDIA_Agent_Output.md", mime="text/markdown", use_container_width=True)
    d2.download_button("⬇️ Download .txt", st.session_state.output, file_name="RDIA_Agent_Output.txt", mime="text/plain", use_container_width=True)

    st.markdown('<div class="output-box">', unsafe_allow_html=True)
    st.markdown(st.session_state.output)
    st.markdown('</div>', unsafe_allow_html=True)

    with st.expander("📋 Raw Markdown (Jira / Confluence)", expanded=False):
        st.code(st.session_state.output, language="markdown")

    st.warning("⚠️ **Human Review Required** — Review all outputs before sharing with stakeholders or loading into Jira.")

st.markdown("---")
st.markdown("<center><small style='color:#94A3B8;'>🤖 RDIA Agent v2.0 | Tool-Calling Agentic System | Enterprise SDLC Accelerator | Powered by Anthropic Claude</small></center>", unsafe_allow_html=True)
