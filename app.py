
import json
import uuid

import pandas as pd
import streamlit as st

from memory_manager import (
    get_user_memory,
    clear_user_memory
)

from langgraph.types import Command
from agent import graph
from parallel_analysis import MAX_CONCURRENCY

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

# Stable identity across hiring requests
# within the current Streamlit session.

if "user_id" not in st.session_state:

    st.session_state.user_id = str(
        uuid.uuid4()
    )
# ==========================================
# AGENT EXECUTION
# ==========================================
def get_config():

    return {

        "configurable": {

            "thread_id": (
                st.session_state.thread_id
            ),

            "user_id": (
                st.session_state.user_id
            )
        },

        "max_concurrency": MAX_CONCURRENCY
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

    # LEFT COLUMN
    with col1:

        role = st.text_input(
            "Job role",
            placeholder="e.g. Data Analyst"
        )

        seniority = st.selectbox(
            "Seniority",
            [
                "Use memory / Not specified",
                "Any",
                "Entry-level",
                "Mid-level",
                "Senior"
            ]
        )

        currency = st.selectbox(
            "Preferred currency",
            [
                "Use memory / Not specified",
                "Auto",
                "INR",
                "USD",
                "GBP",
                "EUR",
                "CAD",
                "AUD"
            ]
        )

    # RIGHT COLUMN
    with col2:

        location = st.text_input(
            "Location",
            placeholder="e.g. Bangalore or Texas"
        )

        work_mode = st.selectbox(
            "Work mode",
            [
                "Use memory / Not specified",
                "Any",
                "Remote",
                "Hybrid",
                "On-site"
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
        width="stretch"
    )


# ==========================================
# RECRUITER MEMORY CONTROLS
# ==========================================

st.subheader("Recruiter Memory")

memory_col1, memory_col2, memory_col3 = (
    st.columns([1, 1, 1])
)

with memory_col1:

    use_memory = st.checkbox(
        "Use remembered preferences",
        value=True,
        key="use_memory_main",
        help=(
            "Fill unspecified preferences using "
            "previous hiring requests."
        )
    )

with memory_col2:

    remember_preferences = st.checkbox(
        "Remember my preferences",
        value=False,
        key="remember_preferences_main",
        help=(
            "Save preferences after completing "
            "the market analysis."
        )
    )

with memory_col3:

    if st.button(
        "🗑️ Clear saved preferences",
        key="clear_memory_main",
        width="stretch"
    ):

        clear_user_memory(
            st.session_state.user_id
        )

        st.session_state.agent_result = None
        st.session_state.thread_id = None
        st.session_state.execution_error = None

        st.session_state.memory_cleared = True

        st.rerun()


# ==========================================
# DISPLAY SAVED PREFERENCES
# ==========================================

if st.session_state.pop("memory_cleared", False):

    st.success(
        "Saved preferences cleared successfully."
    )

profile = get_user_memory(
    st.session_state.user_id
)

if profile:

    st.success(
        "Previous recruiter preferences available."
    )

    with st.expander("View remembered preferences"):

        col1, col2, col3 = st.columns(3)

        with col1:

            st.write(
                "**Last role:**",
                profile.get("last_role")
                or "Not specified"
            )

            st.write(
                "**Location:**",
                profile.get("preferred_location")
                or "Not specified"
            )

        with col2:

            st.write(
                "**Seniority:**",
                profile.get("preferred_seniority")
                or "Any"
            )

            st.write(
                "**Work mode:**",
                profile.get("preferred_work_mode")
                or "Any"
            )

        with col3:

            st.write(
                "**Currency:**",
                profile.get("preferred_currency")
                or "Auto"
            )

            st.write(
                "**Completed requests:**",
                profile.get("completed_requests", 0)
            )

else:

    st.caption("No saved preferences yet.")

st.caption(
    "Memory is isolated to your current "
    "session and is not permanent."
)

if submitted:

    initial_state = {

        "role": role.strip(),

        "location": location.strip(),

        "seniority": (
            ""
            if seniority == "Use memory / Not specified"
            else seniority
        ),

        "work_mode": (
            ""
            if work_mode == "Use memory / Not specified"
            else work_mode
        ),

        "currency": (
            ""
            if currency == "Use memory / Not specified"
            else currency
        ),

        "use_memory": use_memory,

        "remember_preferences": (
            remember_preferences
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


## ==========================================
# HUMAN-IN-THE-LOOP
# ==========================================

if result and result.get("__interrupt__"):

    payload = result["__interrupt__"][0].value

    interrupt_type = payload.get(
        "type",
        "clarification"
    )

    st.divider()

    # ======================================
    # HITL 1: CLARIFICATION
    # ======================================

    if interrupt_type == "clarification":

        questions = payload.get("questions", [])

        st.subheader(
            "Additional Details Required"
        )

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
                questions,
                start=1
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
                width="stretch"
            )

        if resume:

            with st.spinner(
                "Resuming the agent..."
            ):

                resume_agent(answers)

            st.rerun()

    # ======================================
    # HITL 2: SEARCH PLAN APPROVAL
    # ======================================

    elif interrupt_type == "plan_approval":

        st.subheader(
            "Review Your Search Plan"
        )

        st.info(
            "The agent has generated a search plan. "
            "Review or edit it before fetching jobs."
        )

        plan = payload["search_plan"]

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Location",
            plan["location"]
        )

        col2.metric(
            "Country",
            plan["country_code"].upper()
        )

        col3.metric(
            "Currency",
            plan["currency"]
        )

        st.write("**Search strategy rationale**")

        st.write(plan.get("rationale", ""))

        with st.form(
            f"plan_approval_"
            f"{st.session_state.thread_id}"
        ):

            search_query = st.text_input(
                "Primary search query",
                value=plan["search_query"]
            )

            title_variants = st.text_area(
                "Related job titles",
                value="\n".join(
                    plan["title_variants"]
                ),
                help="Enter one job title per line."
            )

            col1, col2 = st.columns(2)

            with col1:

                date_range = st.number_input(
                    "Search date range (days)",
                    min_value=1,
                    max_value=90,
                    value=int(
                        plan["date_range_days"]
                    ),
                    step=1
                )

            with col2:

                target_postings = st.number_input(
                    "Target job postings",
                    min_value=1,
                    max_value=300,
                    value=int(
                        plan["target_postings"]
                    ),
                    step=1
                )

            st.caption(
                "The agent may broaden the approved "
                "search using related titles and a "
                "longer date range if too few "
                "relevant postings are available."
            )

            approve = st.form_submit_button(
                "Approve Plan and Fetch Jobs",
                type="primary",
                width="stretch"
            )

        if approve:

            if not search_query.strip():

                st.error(
                    "Search query cannot be empty."
                )

            else:

                edited_plan = {
                    "search_query": (
                        search_query.strip()
                    ),

                    "title_variants": [
                        title.strip()
                        for title in (
                            title_variants.splitlines()
                        )
                        if title.strip()
                    ],

                    "date_range_days": int(
                        date_range
                    ),

                    "target_postings": int(
                        target_postings
                    )
                }

                with st.spinner(
                    "Fetching jobs using the "
                    "approved search plan..."
                ):

                    resume_agent({
                        "approved": True,
                        "edits": edited_plan
                    })

                st.rerun()

    else:

        st.error(
            "Unrecognized agent interrupt."
        )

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
    # ======================================
    # MEMORY STATUS
    # ======================================

    memory_info = report.get(
        "run_notes", {}
    ).get(
        "long_term_memory", {}
    )

    applied = memory_info.get(
        "applied_preferences", {}
    )

    if applied:

        st.info(
            "Remembered preferences were "
            "applied to this hiring request."
        )

        with st.expander(
            "View applied preferences"
        ):

            st.json(applied)

    if result.get("memory_saved"):

        st.caption(
            "Recruiter preferences saved "
            "for future hiring requests."
        )

    parallel_info = report.get(
        "run_notes", {}
    ).get(
        "parallel_analysis", {}
    )

    if parallel_info.get("enabled"):

        st.success(
            "Parallel analysis completed "
            "using LangGraph Send API."
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total batches",
            parallel_info.get("total_batches", 0)
        )

        col2.metric(
            "Successful batches",
            parallel_info.get("successful_batches", 0)
        )

        col3.metric(
            "Partial batches",
            parallel_info.get("partial_batches", 0)
        )

        col4.metric(
            "Failed batches",
            parallel_info.get("failed_batches", 0)
        )

    else:

        st.caption(
            "Analysis mode: Sequential processing. "
            "Parallel processing is automatically "
            "activated for more than 200 postings."
        )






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





