
import json
import uuid

import pandas as pd
import streamlit as st

from langgraph.types import Command
from agent import graph


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Talent Market Scout",
    page_icon="📊",
    layout="wide"
)


# ==========================================
# SESSION STATE
# ==========================================

defaults = {
    "thread_id": None,
    "agent_result": None,
    "execution_error": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# AGENT EXECUTION
# ==========================================

def get_config():

    return {
        "configurable": {
            "thread_id": st.session_state.thread_id
        }
    }


def start_agent(initial_state):

    # Every new search gets a separate thread.
    st.session_state.thread_id = str(uuid.uuid4())

    st.session_state.agent_result = None
    st.session_state.execution_error = None

    try:

        result = graph.invoke(
            initial_state,
            config=get_config()
        )

        st.session_state.agent_result = result

    except Exception as exc:

        st.session_state.execution_error = (
            f"Agent execution failed: "
            f"{type(exc).__name__}"
        )


def resume_agent(answers):

    st.session_state.execution_error = None

    try:

        result = graph.invoke(
            Command(resume=answers),
            config=get_config()
        )

        st.session_state.agent_result = result

    except Exception as exc:

        st.session_state.execution_error = (
            f"Agent resume failed: "
            f"{type(exc).__name__}"
        )


# ==========================================
# HEADER
# ==========================================

st.title("📊 Talent Market Scout")

st.caption(
    "AI-powered talent market intelligence "
    "using LangGraph, Gemini and Adzuna."
)


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.header("About")

    st.write(
        "Research hiring activity, compensation "
        "and observed skill requirements using "
        "real job advertisements."
    )

    st.divider()

    st.subheader("Technology Stack")

    st.markdown("""
    - LangGraph
    - LangChain
    - Google Gemini
    - Adzuna Jobs API
    - Pydantic
    - Streamlit
    """)

    st.divider()

    st.subheader("Agent Workflow")

    st.markdown("""
    1. Understand hiring request
    2. Clarify ambiguous details
    3. Generate search plan
    4. Retrieve relevant postings
    5. Analyze market evidence
    6. Generate structured report
    """)

    st.divider()

    st.caption(
        "Data provided by Adzuna. Results reflect "
        "a retrieved sample, not the complete market."
    )

    st.markdown(
        "[Visit Adzuna](https://www.adzuna.co.uk/)"
    )

    if st.button(
        "Reset session",
        use_container_width=True
    ):

        for key in defaults:
            st.session_state[key] = defaults[key]

        st.rerun()


# ==========================================
# HIRING REQUEST FORM
# ==========================================

st.subheader("Hiring Request")

with st.form("hiring_request_form"):

    col1, col2 = st.columns(2)

    with col1:

        role = st.text_input(
            "Job role",
            placeholder="e.g. Data Analyst"
        )

        seniority = st.selectbox(
            "Seniority",
            [
                "Any",
                "Entry-level",
                "Mid-level",
                "Senior"
            ]
        )

    with col2:

        location = st.text_input(
            "Location",
            placeholder="e.g. Bangalore or Texas"
        )

        work_mode = st.selectbox(
            "Work mode",
            [
                "Any",
                "Remote",
                "Hybrid",
                "On-site"
            ]
        )

    currency = st.selectbox(
        "Preferred currency",
        [
            "Auto",
            "INR",
            "USD",
            "GBP",
            "EUR",
            "CAD",
            "AUD"
        ]
    )

    st.caption(
        "Work-mode and seniority preferences "
        "are not fully enforced. Salary reporting "
        "currently uses the source country's currency."
    )

    submitted = st.form_submit_button(
        "Analyze Talent Market",
        type="primary",
        use_container_width=True
    )


if submitted:

    initial_state = {
        "role": role.strip(),
        "location": location.strip(),

        "seniority": (
            "" if seniority == "Any"
            else seniority
        ),

        "work_mode": work_mode,

        "currency": (
            "" if currency == "Auto"
            else currency
        ),

        "postings": [],
        "retry_count": 0,
        "errors": [],
        "run_notes": []
    }

    with st.spinner(
        "Agent is researching the talent market..."
    ):

        start_agent(initial_state)


# ==========================================
# ERROR HANDLING
# ==========================================

if st.session_state.execution_error:

    st.error(
        st.session_state.execution_error
    )


result = st.session_state.agent_result


# ==========================================
# HUMAN-IN-THE-LOOP
# ==========================================

if result and result.get("__interrupt__"):

    payload = result["__interrupt__"][0].value

    questions = payload.get("questions", [])

    st.divider()

    st.subheader("Additional Details Required")

    st.warning(
        payload.get(
            "message",
            "Please clarify your hiring request."
        )
    )

    attempt = result.get(
        "clarification_attempts", 0
    )

    st.caption(
        f"Clarification attempt {attempt + 1} of 3"
    )

    with st.form(
        f"clarification_form_"
        f"{st.session_state.thread_id}_{attempt}"
    ):

        answers = {}

        for index, question in enumerate(
            questions, start=1
        ):

            answers[f"answer_{index}"] = (
                st.text_input(
                    question,
                    key=(
                        f"answer_"
                        f"{st.session_state.thread_id}_"
                        f"{attempt}_{index}"
                    )
                )
            )

        resume = st.form_submit_button(
            "Continue Analysis",
            type="primary",
            use_container_width=True
        )

    if resume:

        with st.spinner(
            "Resuming the agent..."
        ):

            resume_agent(answers)

        st.rerun()


# ==========================================
# FAILED CLARIFICATION
# ==========================================

elif result and not result.get("report_json"):

    st.error(
        "The agent could not complete the request."
    )

    for error in result.get("errors", []):
        st.write(error)

    st.info(
        "Start a new search with a more "
        "specific role and location."
    )


# ==========================================
# REPORT DASHBOARD
# ==========================================

elif result and result.get("report_json"):

    report = result["report_json"]

    demand = report["demand"]
    compensation = report["compensation"]
    skills = report["skills"]
    recommendations = report["recommendations"]
    outlook = report["hiring_outlook"]

    st.divider()

    st.success("Market analysis completed.")

    st.header(
        f"{report['role']} — {report['location']}"
    )

    st.write(report["executive_summary"])

    if result.get("errors"):

        st.warning(
            "The report was generated with "
            "some execution limitations. "
            "Review the run notes."
        )

    if demand["total_postings"] == 0:

        st.warning(
            "No relevant postings were retrieved. "
            "Market conclusions are unavailable."
        )

    # --------------------------------------
    # KPI CARDS
    # --------------------------------------

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Relevant postings",
        demand["total_postings"]
    )

    c2.metric(
        "Unique employers",
        demand["unique_employers"]
    )

    c3.metric(
        "Last 7 days",
        demand["recent_7_days"]
    )

    c4.metric(
        "Salary disclosure",
        f"{compensation['disclosure_share']:.1%}"
    )

    # --------------------------------------
    # REPORT TABS
    # --------------------------------------

    (
        demand_tab,
        salary_tab,
        skills_tab,
        insights_tab,
        report_tab,
        notes_tab
    ) = st.tabs([
        "Demand",
        "Compensation",
        "Skills",
        "Insights",
        "Full Report",
        "Run Notes"
    ])

    # --------------------------------------
    # DEMAND
    # --------------------------------------

    with demand_tab:

        st.subheader("Hiring Activity")

        activity = pd.DataFrame({
            "Period": [
                "Last 7 days",
                "Last 30 days",
                "Last 60 days",
                "Last 90 days"
            ],
            "Postings": [
                demand["recent_7_days"],
                demand["recent_30_days"],
                demand["recent_60_days"],
                demand["recent_90_days"]
            ]
        })

        st.bar_chart(
            activity.set_index("Period")
        )

        st.caption(
            "These are cumulative counts within "
            "the retrieved sample, not separate "
            "time intervals or total market demand."
        )

        st.subheader("Top Hiring Employers")

        employers = pd.DataFrame([
            {
                "Employer": item["company"],
                "Postings": item["posting_count"]
            }
            for item in demand["top_employers"]
        ])

        if not employers.empty:

            st.bar_chart(
                employers.set_index("Employer")
            )

            st.dataframe(
                employers,
                hide_index=True,
                use_container_width=True
            )

        else:

            st.info("No employer data available.")

    # --------------------------------------
    # COMPENSATION
    # --------------------------------------

    with salary_tab:

        st.subheader("Compensation Analysis")

        currency_code = compensation["currency"]

        st.caption(
            f"Currency: {currency_code} | "
            "Target normalization period: Annual"
        )

        def money(value):

            if value is None:
                return "Unavailable"

            return f"{currency_code} {value:,.0f}"

        s1, s2, s3 = st.columns(3)

        s1.metric(
            "Median salary",
            money(compensation["salary_median"])
        )

        s2.metric(
            "25th percentile",
            money(compensation["salary_q1"])
        )

        s3.metric(
            "75th percentile",
            money(compensation["salary_q3"])
        )

        st.write(
            "Disclosed salary postings:",
            compensation["disclosed_count"]
        )

        st.write(
            "Usable salary observations:",
            compensation["usable_salary_count"]
        )

        if compensation["usable_salary_count"] == 0:

            st.warning(
                "No salary values could be "
                "normalized to a verified "
                "annual period."
            )

        st.info(
            recommendations["salary_guidance"]
        )

    # --------------------------------------
    # SKILLS
    # --------------------------------------

    with skills_tab:

        st.subheader("Observed Skills")

        k1, k2, k3 = st.columns(3)

        k1.metric(
            "Processed postings",
            skills["analyzed_postings"]
        )

        k2.metric(
            "Postings with skills",
            skills["postings_with_skills"]
        )

        k3.metric(
            "Skill coverage",
            f"{skills['skill_coverage']:.1%}"
        )

        skill_df = pd.DataFrame([
            {
                "Skill": item["skill"],
                "Postings": item["count"],
                "Percentage": item["percentage"]
            }
            for item in skills["top_skills"]
        ])

        if not skill_df.empty:

            st.bar_chart(
                skill_df.head(10)
                .set_index("Skill")["Postings"]
            )

            st.dataframe(
                skill_df,
                hide_index=True,
                use_container_width=True
            )

        else:

            st.info("No skills extracted.")

        st.caption(
            "Skills are extracted from partial "
            "job descriptions. Missing mentions "
            "do not imply missing requirements."
        )

    # --------------------------------------
    # INSIGHTS
    # --------------------------------------

    with insights_tab:

        st.subheader("Key Market Insights")

        for insight in report["insights"]:

            with st.container(border=True):

                st.markdown(
                    f"### {insight['category']}"
                )

                st.write(insight["finding"])

                st.write(
                    f"Confidence: "
                    f"**{insight['confidence']}**"
                )

                st.caption(
                    f"Evidence count: "
                    f"{insight['evidence_count']}"
                )

                st.write(insight["rationale"])

        st.subheader("Hiring Recommendations")

        st.write(
            "**Recommended title:**",
            recommendations["recommended_title"]
        )

        st.write(
            "**Salary guidance:**",
            recommendations["salary_guidance"]
        )

        st.write(
            "**Skills to investigate:**",
            ", ".join(
                recommendations["recommended_skills"]
            ) or "Unavailable"
        )

        st.subheader("Hiring Outlook")

        st.info(
            f"{outlook['classification']} — "
            f"{outlook['confidence']} confidence"
        )

        st.write(outlook["rationale"])

    # --------------------------------------
    # FULL REPORT
    # --------------------------------------

    with report_tab:

        st.markdown(
            result["report_markdown"]
        )

    # --------------------------------------
    # RUN NOTES
    # --------------------------------------

    with notes_tab:

        st.subheader("Search and Execution History")

        st.json(report["run_notes"])

        st.subheader("Limitations")

        for limitation in report["limitations"]:
            st.write(f"- {limitation}")

    # --------------------------------------
    # DOWNLOADS
    # --------------------------------------

    st.divider()

    st.subheader("Download Market Brief")

    d1, d2 = st.columns(2)

    with d1:

        st.download_button(
            label="Download JSON",
            data=json.dumps(
                report,
                indent=2,
                ensure_ascii=False
            ),
            file_name="market_brief.json",
            mime="application/json",
            use_container_width=True
        )

    with d2:

        st.download_button(
            label="Download Markdown",
            data=result["report_markdown"],
            file_name="market_brief.md",
            mime="text/markdown",
            use_container_width=True
        )





