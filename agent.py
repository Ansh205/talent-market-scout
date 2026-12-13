import os
import re
import json
import statistics
from collections import Counter
from datetime import datetime, timezone
from typing import TypedDict, Optional, Any
from llm_utils import invoke_structured
import requests
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.runnables import RunnableConfig
from langgraph.store.base import BaseStore

from memory_manager import (
    memory_store,
    get_user_memory,
    save_user_memory,
    apply_memory
)
from market_analysis import (
    analyze_demand,
    analyze_salaries,
    analyze_skills
)

from report_generator import (
    generate_market_brief,
    render_markdown
)

import operator

from typing import Annotated

from parallel_analysis import (
    BATCH_SIZE,
    SkillWorkerState,
    dispatch_skill_batches,
    process_skill_batch,
    merge_skill_batches
)

load_dotenv()

#MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
#llm = ChatOpenAI(model=MODEL_NAME, temperature=0)

MODEL_NAME = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.1-flash-lite"
)

llm = ChatGoogleGenerativeAI(
    model=MODEL_NAME,
    google_api_key=os.getenv("GOOGLE_API_KEY"),
    temperature=0,
    max_retries=2
)

class SearchPlan(BaseModel):

    search_query: str = Field(
        description="Primary job title to search"
    )

    title_variants: list[str] = Field(
        description="Alternative relevant job titles"
    )

    location: str = Field(
        description="Geographic location for the search"
    )

    country_code: str = Field(
        description="Adzuna country code such as in, us, gb"
    )

    currency: str = Field(
        description="Native salary currency of the country"
    )

    target_postings: int = Field(
        default=50,
        ge=1,
        le=300
    )

    date_range_days: int = Field(
        default=30,
        ge=1,
        le=90
    )

    rationale: str = Field(
        description="Reason behind the search strategy"
    )

class BatchSkills(BaseModel):
    skills_by_job: list[list[str]] = Field(
        description="One list of normalized technical/business skills for each job, in the same order as input"
    )


class Insight(BaseModel):
    finding: str
    confidence: str = Field(description="Exactly High, Medium, or Low")
    postings_count: int
    rationale: str


class MarketBrief(BaseModel):
    summary: str
    insights: list[Insight]
    suggested_job_title: str
    recommended_salary_band: str
    salary_currency: str
    salary_period: str
    top_skills_to_highlight: list[str]
    hiring_outlook: str = Field(description="Exactly Favourable, Competitive, or Hard to fill")
    hiring_outlook_reason: str
    demand_volume: int
    recent_postings_count: int
    top_employers: list[str]
    salary_min: Optional[float] = None
    salary_q1: Optional[float] = None
    salary_median: Optional[float] = None
    salary_q3: Optional[float] = None
    salary_max: Optional[float] = None
    salary_disclosure_share: float
    assumptions: list[str]
    run_notes: list[str]


class AgentState(TypedDict, total=False):
    role: str
    location: str
    seniority: str
    work_mode: str
    currency: str
    clarification_answers: dict
    questions: list[str]
    is_clear: bool
    search_plan: dict
    search_query: str
    postings: list[dict]
    retry_count: int
    min_postings: int
    errors: list[str]
    skill_counts: dict
    analysis: dict
    brief: dict
    markdown: str
    run_notes: list[str]
    country_code: str
    source_currency: str
    search_history: list[dict]
    raw_postings_count: int
    rejected_postings_count: int
    duplicate_postings_count: int
    api_matching_counts: list[int]
    report_json: dict
    report_markdown: str
    clarification_attempts: int
    clarification_history: list[dict]
    location_confirmed: bool
    plan_approved: bool
    original_search_plan: dict
    approved_search_plan: dict
    # Parallel analysis fields

    demand_result: dict

    salary_result: dict

    skills_result: dict

    skill_batch_results: Annotated[
    list[dict],
    operator.add
    ]

    analysis_mode: str

    # Long-term memory fields

    use_memory: bool

    remember_preferences: bool

    memory_loaded: bool

    memory_saved: bool

    memory_applied_fields: dict

    previous_preferences: dict



@tool
def search_jobs(
    query: str,
    location: str,
    country_code: str,
    page: int = 1,
    results_per_page: int = 50,
    max_days_old: int = 30
) -> dict:
    """
    Search real job advertisements using Adzuna.

    Args:
        query: Job title or search keywords.
        location: City or geographic region.
        country_code: Adzuna country code.
        page: Results page number.
        results_per_page: Number of results per page.
        max_days_old: Maximum age of job postings.
    """

    app_id = os.getenv("ADZUNA_APP_ID")
    app_key = os.getenv("ADZUNA_APP_KEY")

    if not app_id or not app_key:
        return {
            "error": "Missing Adzuna credentials",
            "results": []
        }

    country_code = country_code.lower().strip()

    if country_code not in SUPPORTED_COUNTRIES:
        return {
            "error": "Unsupported country",
            "results": []
        }

    url = (
        f"https://api.adzuna.com/v1/api/jobs/"
        f"{country_code}/search/{page}"
    )

    params = {
        "app_id": app_id,
        "app_key": app_key,
        "title_only": query,
        "where": location,
        "results_per_page": min(
            max(results_per_page, 1), 50
        ),
        "max_days_old": min(
            max(max_days_old, 1), 90
        ),
        "sort_by": "relevance",
        "content-type": "application/json"
    }

    try:

        response = requests.get(
            url,
            params=params,
            timeout=30
        )

        if response.status_code == 429:
            return {
                "error": "Adzuna API rate limit exceeded",
                "results": []
            }

        if response.status_code != 200:
            return {
                "error": (
                    f"Adzuna API returned "
                    f"HTTP {response.status_code}"
                ),
                "results": []
            }

        data = response.json()

        return {
            "count": data.get("count", 0),
            "results": data.get("results", []),
            "country_code": country_code,
            "currency": SUPPORTED_COUNTRIES[country_code],
            "query": query,
            "location": location,
            "page": page
        }

    except requests.Timeout:
        return {
            "error": "Adzuna request timed out",
            "results": []
        }

    except requests.RequestException:
        return {
            "error": "Adzuna network request failed",
            "results": []
        }

    except ValueError:
        return {
            "error": "Invalid JSON returned by Adzuna",
            "results": []
        }


def _normalize_job(raw: dict) -> dict:

    location = raw.get("location") or {}
    company = raw.get("company") or {}

    # Also support jobs that have already been normalized.
    if isinstance(location, str):
        location = {"display_name": location}

    if isinstance(company, str):
        company = {"display_name": company}

    return {
        "id": str(raw.get("id") or ""),

        "title": raw.get("title") or "Unknown title",

        "company": company.get(
            "display_name", "Not disclosed"
        ),

        "location": location.get(
            "display_name", "Not disclosed"
        ),

        "description": (
            raw.get("description") or ""
        )[:5000],

        "created": raw.get("created"),

        "url": raw.get("redirect_url") or raw.get("url"),

        "salary_min": raw.get("salary_min"),

        "salary_max": raw.get("salary_max"),

        "salary_is_predicted": raw.get(
            "salary_is_predicted"
        ),

        "salary_period": raw.get("salary_period"),

        "contract_type": raw.get("contract_type"),

        "contract_time": raw.get("contract_time"),

        "category": raw.get("category")
    }


def _dedupe(jobs: list[dict]) -> list[dict]:

    seen_ids = set()
    seen_signatures = set()

    unique_jobs = []

    for raw in jobs:

        job = _normalize_job(raw)

        job_id = job["id"]

        signature = (
            normalize_title(job["title"]),
            job["company"].lower().strip(),
            job["location"].lower().strip(),
            re.sub(
                r"\s+",
                " ",
                job["description"].lower()
            ).strip()
        )

        if job_id and job_id in seen_ids:
            continue

        if (
            job["description"]
            and signature in seen_signatures
        ):
            continue

        if job_id:
            seen_ids.add(job_id)

        seen_signatures.add(signature)

        unique_jobs.append(job)

    return unique_jobs



def _is_request_clear(
    state: AgentState
) -> tuple[bool, list[str]]:

    role = (state.get("role") or "").strip()
    location = (state.get("location") or "").strip()

    vague_roles = {
        "engineer",
        "developer",
        "analyst",
        "manager",
        "designer",
        "specialist",
        "consultant",
        "executive"
    }

    broad_locations = {
        "texas",
        "california",
        "india",
        "usa",
        "united states",
        "uk",
        "europe"
    }

    questions = []

    if not role:
        questions.append(
            "What job role are you hiring for?"
        )

    elif role.lower() in vague_roles:
        questions.append(
            f"What type of {role.lower()} "
            "are you hiring for?"
        )

    if not location:
        questions.append(
            "Which city, region or country "
            "should I search?"
        )

    elif (
        location.lower() in broad_locations
        and not state.get("location_confirmed", False)
    ):
        questions.append(
            f"Should I search across {location} "
            "or focus on a particular city?"
        )

    return len(questions) == 0, questions[:3]

def load_memory_node(
    state: AgentState,
    config: RunnableConfig,
    *,
    store: BaseStore
):

    user_id = config.get(
        "configurable", {}
    ).get("user_id")

    if (
        not user_id
        or not state.get("use_memory", False)
    ):

        return {
            "memory_loaded": False,
            "memory_saved": False,
            "memory_applied_fields": {},
            "previous_preferences": {}
        }

    profile = get_user_memory(
        user_id,
        store
    )

    if not profile:

        print("[Memory] No previous preferences.")

        return {
            "memory_loaded": False,
            "memory_saved": False,
            "memory_applied_fields": {},
            "previous_preferences": {}
        }

    updates = apply_memory(
        state,
        profile
    )

    print(
        "[Memory] Previous preferences retrieved."
    )

    print(
        f"[Memory] Applied fields: "
        f"{list(updates.keys())}"
    )

    # Exclude internal thread identifiers
    # from the reportable memory snapshot.
    public_profile = {
        key: value
        for key, value in profile.items()
        if key != "completed_threads"
    }

    return {

        **updates,

        "memory_loaded": True,

        "memory_saved": False,

        "memory_applied_fields": updates,

        "previous_preferences": public_profile
    }

def intake_node(state: AgentState):

    clear, questions = _is_request_clear(state)

    return {
        "is_clear": clear,
        "questions": questions,
        "retry_count": 0,
        "min_postings": 30,
        "postings": [],
        "raw_postings_count": 0,
        "rejected_postings_count": 0,
        "duplicate_postings_count": 0,
        "api_matching_counts": [],
        "search_history": [],
        "errors": [],
        "run_notes": [],
        "clarification_attempts": 0,
        "clarification_history": [],
        "clarification_answers": {},
        "location_confirmed": False,
        "plan_approved": False,
        "original_search_plan": {},
        "approved_search_plan": {}
    }

def route_after_intake(state: AgentState):
    return "plan_search" if state.get("is_clear") else "clarify_user"


def clarify_node(state: AgentState):

    questions = state.get("questions", [])

    answers = interrupt({
        "type": "clarification",
        "message": (
            "I need a little more detail "
            "before searching."
        ),
        "questions": questions
    })

    if not isinstance(answers, dict):
        answers = {"answer_1": str(answers)}

    role = state.get("role", "")
    location = state.get("location", "")
    seniority = state.get("seniority", "")
    work_mode = state.get("work_mode", "Any")

    location_confirmed = state.get(
        "location_confirmed", False
    )

    vague_answers = {
        "",
        "any",
        "anything",
        "not sure",
        "don't know",
        "i don't know",
        "whatever",
        "none",
        "no preference",
        "same",
        "unknown"
    }

    merged = dict(
        state.get("clarification_answers") or {}
    )

    merged.update(answers)

    for index, question in enumerate(questions):

        q = question.lower()

        if "role" in q or "type of" in q:
            field = "role"

        elif (
            "location" in q
            or "city" in q
            or "region" in q
            or "country" in q
        ):
            field = "location"

        elif "seniority" in q:
            field = "seniority"

        elif "work mode" in q:
            field = "work_mode"

        else:
            continue

        value = answers.get(
            field,
            answers.get(f"answer_{index + 1}", "")
        )

        value = str(value or "").strip()

        if value.lower() in vague_answers:
            continue

        if field == "role":

            role = value

        elif field == "location":

            normalized = value.lower()

            if normalized in {
                "all",
                "all of it",
                "entire region",
                "statewide",
                "all cities",
                location.lower(),
                f"all of {location.lower()}",
                f"across {location.lower()}"
            }:
                location_confirmed = True

            else:
                location = value
                location_confirmed = False

        elif field == "seniority":

            seniority = value

        elif field == "work_mode":

            work_mode = value

    updated_state = {
        **state,
        "role": role,
        "location": location,
        "seniority": seniority,
        "work_mode": work_mode,
        "location_confirmed": location_confirmed
    }

    clear, remaining_questions = (
        _is_request_clear(updated_state)
    )

    attempts = state.get(
        "clarification_attempts", 0
    ) + 1

    history = list(
        state.get("clarification_history") or []
    )

    history.append({
        "attempt": attempts,
        "questions": questions,
        "answers": answers,
        "resolved": clear
    })

    notes = list(state.get("run_notes") or [])

    notes.append(
        f"Clarification attempt {attempts}: "
        f"{json.dumps(answers)}"
    )

    return {
        "role": role,
        "location": location,
        "seniority": seniority,
        "work_mode": work_mode,

        "location_confirmed": location_confirmed,

        "clarification_answers": merged,
        "clarification_attempts": attempts,
        "clarification_history": history,

        "is_clear": clear,
        "questions": remaining_questions,

        "run_notes": notes
    }
def clarification_failed_node(state: AgentState):

    errors = list(state.get("errors") or [])

    errors.append(
        "Unable to resolve the hiring request "
        "after three clarification attempts."
    )

    return {
        "errors": errors,
        "is_clear": False
    }

def route_after_clarification(state: AgentState):

    if state.get("is_clear"):
        return "plan_search"

    if state.get("clarification_attempts", 0) >= 3:
        return "clarification_failed"

    return "clarify_user"


SUPPORTED_COUNTRIES = {
    "in": "INR",
    "us": "USD",
    "gb": "GBP",
    "ca": "CAD",
    "au": "AUD",
    "de": "EUR",
    "fr": "EUR",
    "nl": "EUR",
    "nz": "NZD",
    "sg": "SGD",
    "za": "ZAR",
    "br": "BRL",
    "at": "EUR",
    "it": "EUR",
    "pl": "PLN",
    "es": "EUR"
}


def plan_search_node(state: AgentState):

    prompt = f"""
    You are a talent market research specialist.

    Create a search plan for the following hiring request.

    Role: {state.get('role')}
    Location: {state.get('location')}
    Seniority: {state.get('seniority', 'Any')}
    Work mode: {state.get('work_mode', 'Any')}

    Instructions:

    1. Identify the country from the location.
    2. Select the correct Adzuna country code.
    3. Generate a concise primary search query.
    4. Generate 3-5 closely related job titles.
    5. Preserve the requested job family.
    6. Do not change the requested geography.
    7. Target 50 postings from the last 30 days.
    8. Use the native currency of the country.
    9. Do not invent salary or job market statistics.
    10. Do not substitute an unrelated country.

    Supported countries and currencies:
    {SUPPORTED_COUNTRIES}

    Return the structured search plan.




    Additional title variant rules:

    
    - Generate only closely equivalent job titles.
    - Do not include adjacent but different professions.
    - Preserve the requested seniority when specified.
    - Do not broaden the search to unrelated job families.

    Examples:

    Data Analyst:
    Valid: Junior Data Analyst, Reporting Analyst,
    BI Analyst, Senior Data Analyst (if seniority is unrestricted).
    Invalid: Data Engineer, Data Scientist, Finance Manager.

    Software Engineer:
    Valid: Software Developer, Application Software Engineer,
    Software Development Engineer.
    Invalid: Technical Program Manager, Product Manager,
    Data Analyst.

    Prefer precision over the number of title variants.
    """

    #plan = llm.with_structured_output(
    #    SearchPlan
    #).invoke(prompt)
    plan = invoke_structured(
    llm=llm,
    schema=SearchPlan,
    prompt=prompt,
    max_attempts=3
)

    if plan.country_code not in SUPPORTED_COUNTRIES:
        raise ValueError(
            "Unsupported country for Adzuna search."
        )

    plan.currency = SUPPORTED_COUNTRIES[
        plan.country_code
    ]

    return {
        "search_plan": plan.model_dump(),
        "search_query": plan.search_query,
        "country_code": plan.country_code,
        "source_currency": plan.currency,
        "search_history": [],
        "run_notes": state.get("run_notes", []) + [
            f"Search plan created: {plan.model_dump()}"
        ]
    }

def approve_plan_node(state: AgentState):

    original_plan = dict(state["search_plan"])

    response = interrupt({
        "type": "plan_approval",
        "message": (
            "Review or edit the search plan "
            "before fetching job postings."
        ),
        "search_plan": original_plan
    })

    if not isinstance(response, dict):
        raise ValueError(
            "Invalid search plan approval response."
        )

    if response.get("approved") is not True:
        raise ValueError(
            "Search plan was not approved."
        )

    edits = response.get("edits", {})

    if not isinstance(edits, dict):
        raise ValueError("Invalid search plan edits.")

    allowed_fields = {
        "search_query",
        "title_variants",
        "date_range_days",
        "target_postings"
    }

    updated_plan = {
        **original_plan,
        **{
            key: value
            for key, value in edits.items()
            if key in allowed_fields
        }
    }

    # Validate the edited plan using Pydantic.
    validated_plan = SearchPlan.model_validate(
        updated_plan
    )

    validated_plan.search_query = (
        validated_plan.search_query.strip()
    )

    if not validated_plan.search_query:
        raise ValueError(
            "Search query cannot be empty."
        )

    validated_plan.title_variants = list(
        dict.fromkeys(
            title.strip()
            for title in validated_plan.title_variants
            if title.strip()
        )
    )

    # Include the approved primary query in
    # the relevance-filtering strategy.
    if validated_plan.search_query not in (
        validated_plan.title_variants
    ):
        validated_plan.title_variants.insert(
            0,
            validated_plan.search_query
        )

    final_plan = validated_plan.model_dump()

    notes = list(state.get("run_notes") or [])

    notes.append(
        "Search plan reviewed and approved by user."
    )

    notes.append(
        f"Approved search plan: {final_plan}"
    )

    print("\n--- SEARCH PLAN APPROVED ---")

    print(
        json.dumps(
            final_plan,
            indent=2,
            ensure_ascii=False
        )
    )

    return {
        "original_search_plan": original_plan,
        "approved_search_plan": final_plan,
        "search_plan": final_plan,
        "search_query": validated_plan.search_query,
        "country_code": validated_plan.country_code,
        "source_currency": validated_plan.currency,
        "plan_approved": True,
        "min_postings": min(
            30,
            validated_plan.target_postings
        ),
        "run_notes": notes
    }

def normalize_title(title: str) -> str:

    title = title.lower().strip()

    replacements = {
        "sr.": "senior",
        "jr.": "junior",
        "sr ": "senior ",
        "jr ": "junior ",
        "business intelligence": "bi",
        "software development engineer": "software engineer"
    }

    for old, new in replacements.items():
        title = title.replace(old, new)

    title = re.sub(r"[^a-z0-9\s]", " ", title)
    title = re.sub(r"\s+", " ", title)

    return title.strip()


def is_relevant_job(
    job: dict,
    role: str,
    title_variants: list[str],
    seniority: str = ""
) -> bool:

    job_title = normalize_title(
        job.get("title", "")
    )

    primary_role = normalize_title(role)

    accepted_titles = [
        primary_role,
        *[
            normalize_title(title)
            for title in title_variants
        ]
    ]

    title_matches = any(
        re.search(
            r"\b" + re.escape(title) + r"\b",
            job_title
        )
        for title in accepted_titles
        if title
    )

    if not title_matches:
        return False

    # Prevent obvious mismatches for entry-level roles.
    seniority = seniority.lower().strip()

    if seniority in {
        "entry-level", "junior", "fresher"
    }:

        senior_keywords = {
            "senior", "lead", "principal",
            "director", "head", "staff"
        }

        if set(job_title.split()) & senior_keywords:
            return False

    return True


def filter_relevant_jobs(
    jobs: list[dict],
    state: AgentState
) -> list[dict]:

    plan = state.get("search_plan") or {}

    role = state.get("role", "")

    variants = plan.get("title_variants", [])

    seniority = state.get("seniority", "")

    return [
        job for job in jobs
        if is_relevant_job(
            job,
            role,
            variants,
            seniority
        )
    ]


def fetch_node(state: AgentState):

    plan = state.get("search_plan") or {}

    query = state.get("search_query") or state["role"]

    location = plan.get("location") or state["location"]

    country = plan["country_code"]

    days = plan.get("date_range_days", 30)

    target = plan.get("target_postings", 50)

    existing = state.get("postings") or []

    errors = list(state.get("errors") or [])

    history = list(state.get("search_history") or [])

    matching_counts = list(
        state.get("api_matching_counts") or []
    )

    raw_count = state.get("raw_postings_count", 0)
    rejected_count = state.get("rejected_postings_count", 0)
    duplicate_count = state.get("duplicate_postings_count", 0)

    unique_jobs = _dedupe(existing)

    tool_model = llm.bind_tools([search_jobs])

    prompt = f"""
    Use the search_jobs tool to retrieve job postings.

    Search query: {query}
    Location: {location}
    Country code: {country}
    Maximum age: {days} days

    Request up to 50 results per page.
    Start with page 1.

    Do not change the requested geography.
    Do not answer from memory.
    """

    try:

        response = tool_model.invoke(prompt)

        calls = response.tool_calls or []

        calls = [
            call for call in calls
            if call["name"] == "search_jobs"
        ]

        if not calls:

            errors.append(
                "Model did not generate a jobs tool call."
            )

            return {"errors": errors}

        # Use the model-selected query and page.
        args = dict(calls[0]["args"])

        # Enforce validated geographic constraints.
        args["country_code"] = country
        args["location"] = location
        args["max_days_old"] = days
        args["results_per_page"] = 50
        args["page"] = 1

        # Restrict queries to the approved search strategy.
        allowed_queries = {
            query.lower().strip(),
            *[
                title.lower().strip()
                for title in plan.get("title_variants", [])
            ]
        }

        selected_query = str(
            args.get("query", query)
        ).lower().strip()

        #if selected_query not in allowed_queries:
        args["query"] = query

        # Fetch up to six pages per search attempt.
        max_pages = 6

        for page in range(1, max_pages + 1):

            args["page"] = page

            result = search_jobs.invoke(args)

            if result.get("error"):

                errors.append(result["error"])

                history.append({
                    "query": args["query"],
                    "page": page,
                    "error": result["error"]
                })

                break

            fetched = result.get("results", [])

            api_count = result.get("count", 0)

            if page == 1:
                matching_counts.append(api_count)

            raw_count += len(fetched)

            normalized = [
                _normalize_job(job)
                for job in fetched
            ]

            relevant = filter_relevant_jobs(
                normalized,
                state
            )

            rejected_count += (
                len(normalized) - len(relevant)
            )

            combined = unique_jobs + relevant

            deduplicated = _dedupe(combined)

            duplicates = (
                len(combined) - len(deduplicated)
            )

            duplicate_count += duplicates

            unique_jobs = deduplicated

            history.append({
                "query": args["query"],
                "location": location,
                "country": country,
                "page": page,
                "api_matching_count": api_count,
                "raw_fetched": len(fetched),
                "relevant_fetched": len(relevant),
                "duplicates_removed": duplicates,
                "unique_total": len(unique_jobs)
            })

            print(
                f"Page {page}: "
                f"Fetched={len(fetched)}, "
                f"Relevant={len(relevant)}, "
                f"Unique total={len(unique_jobs)}"
            )

            if len(unique_jobs) >= target:
                break

            if not fetched or len(fetched) < 50:
                break

    except Exception as exc:

        errors.append(
            f"Fetch node failed: {type(exc).__name__}"
        )

    return {
        "postings": unique_jobs,
        "raw_postings_count": raw_count,
        "rejected_postings_count": rejected_count,
        "duplicate_postings_count": duplicate_count,
        "api_matching_counts": matching_counts,
        "search_history": history,
        "errors": errors,
        "run_notes": (
            state.get("run_notes") or []
        ) + [
            f"Search query: {query}",
            f"Unique relevant postings: {len(unique_jobs)}"
        ]
    }




def route_after_fetch(state: AgentState):

    count = len(state.get("postings") or [])

    retries = state.get("retry_count", 0)

    minimum = state.get("min_postings", 30)

    if count >= minimum:
        return "analyse_market"

    if retries >= 2:
        return "analyse_market"

    return "broaden_search"


def broaden_node(state: AgentState):

    plan = dict(state.get("search_plan") or {})

    retry = state.get("retry_count", 0) + 1

    variants = plan.get("title_variants") or []

    original_query = plan.get(
        "search_query", state["role"]
    )

    current_query = state.get(
        "search_query", original_query
    )

    used_queries = {
        item.get("query", "").lower().strip()
        for item in state.get("search_history", [])
    }

    remaining_variants = [
        title for title in variants
        if title.lower().strip() not in used_queries
        and title.lower().strip() != current_query.lower().strip()
    ]

    if retry == 1:

        new_query = (
            remaining_variants[0]
            if remaining_variants
            else original_query
        )

        plan["date_range_days"] = 60

    else:

        new_query = (
            remaining_variants[0]
            if remaining_variants
            else original_query
        )

        plan["date_range_days"] = 90

    note = (
        f"Broaden attempt {retry}: "
        f"query='{new_query}', "
        f"date range={plan['date_range_days']} days"
    )

    print(note)

    return {
        "retry_count": retry,
        "search_query": new_query,
        "search_plan": plan,
        "run_notes": (
            state.get("run_notes") or []
        ) + [note]
    }



'''
def analyse_node(state: AgentState):

    jobs = state.get("postings") or []

    currency = state.get("source_currency")

    if not currency:
        currency = "Unknown"

    print("\n--- MARKET ANALYSIS ---")

    print(f"Analyzing {len(jobs)} postings")

    # 1. Demand analysis
    demand = analyze_demand(jobs)

    # 2. Salary analysis
    salary = analyze_salaries(
        jobs,
        currency=currency,
        default_period=None
    )

    # 3. Skill extraction
    skills = analyze_skills(
        llm,
        jobs,
        batch_size=25
    )

    errors = list(state.get("errors") or [])

    errors.extend(skills["errors"])

    analysis = {

        "demand": demand,

        "compensation": salary,

        "skills_analysis": skills,

        # Compatibility with existing report node.
        "skills": {
            item["skill"]: item["count"]
            for item in skills["top_skills"]
        },

        "employers": {
            item["company"]: item["posting_count"]
            for item in demand["top_employers"]
        },

        "recent_count": demand["recent_30_days"],

        "salary_values": salary["salary_values"],

        "salary_min": salary["salary_min"],

        "salary_max": salary["salary_max"],

        "salary_median": salary["salary_median"],

        "salary_q1": salary["salary_q1"],

        "salary_q3": salary["salary_q3"],

        "salary_disclosed_jobs": salary["disclosed_count"],

        "salary_usable_jobs": salary["usable_salary_count"]
    }

    notes = list(state.get("run_notes") or [])

    notes.extend([
        f"Analyzed {len(jobs)} unique relevant postings.",

        f"Identified {demand['unique_employers']} employers.",

        f"Salary disclosed in "
        f"{salary['disclosed_count']} postings.",

        f"Usable normalized salaries: "
        f"{salary['usable_salary_count']}.",

        f"Skill extraction succeeded for "
        f"{skills['analyzed_postings']} postings."
    ])

    return {
        "analysis": analysis,
        "errors": errors,
        "run_notes": notes
    }

'''

def analyse_node(state: AgentState):

    jobs = state.get("postings") or []

    currency = (
        state.get("source_currency")
        or "Unknown"
    )

    print("\n--- MARKET ANALYSIS ---")

    print(
        f"Analyzing {len(jobs)} postings"
    )

    # Calculate demand across the complete
    # deduplicated dataset.
    demand = analyze_demand(jobs)

    # Calculate compensation globally.
    salary = analyze_salaries(
        jobs,
        currency=currency,
        default_period=None
    )

    return {

        "demand_result": demand,

        "salary_result": salary
    }

def sequential_skills_node(
    state: AgentState
):

    jobs = state.get("postings") or []

    print(
        f"\n[Sequential] Processing "
        f"{len(jobs)} postings"
    )

    skills = analyze_skills(
        llm,
        jobs,
        batch_size=BATCH_SIZE
    )

    skills["processing_mode"] = "sequential"

    return {

        "skills_result": skills,

        "analysis_mode": "sequential"
    }


def skill_worker_node(
    state: SkillWorkerState
):

    batch_id = state["batch_id"]

    jobs = state["batch_jobs"]

    result = process_skill_batch(
        llm=llm,
        batch_id=batch_id,
        jobs=jobs
    )

    return {

        "skill_batch_results": [
            result
        ]
    }

def aggregate_skills_node(
    state: AgentState
):

    jobs = state.get("postings") or []

    batch_results = state.get(
        "skill_batch_results"
    ) or []

    print(
        f"\n[Aggregation] Received "
        f"{len(batch_results)} batch results"
    )

    skills = merge_skill_batches(
        batch_results=batch_results,
        total_postings=len(jobs)
    )

    return {

        "skills_result": skills,

        "analysis_mode": "parallel_send"
    }

def finalize_analysis_node(
    state: AgentState
):

    jobs = state.get("postings") or []

    demand = state["demand_result"]

    salary = state["salary_result"]

    skills = state["skills_result"]

    mode = state.get(
        "analysis_mode",
        "sequential"
    )

    errors = list(
        state.get("errors") or []
    )

    errors.extend(
        skills.get("errors", [])
    )

    analysis = {

        "demand": demand,

        "compensation": salary,

        "skills_analysis": skills,

        "processing_mode": mode,

        # Preserve compatibility fields.

        "skills": {
            item["skill"]: item["count"]
            for item in skills["top_skills"]
        },

        "employers": {
            item["company"]: item["posting_count"]
            for item in demand["top_employers"]
        },

        "recent_count": demand["recent_30_days"],

        "salary_values": salary["salary_values"],

        "salary_min": salary["salary_min"],

        "salary_max": salary["salary_max"],

        "salary_median": salary["salary_median"],

        "salary_q1": salary["salary_q1"],

        "salary_q3": salary["salary_q3"],

        "salary_disclosed_jobs": (
            salary["disclosed_count"]
        ),

        "salary_usable_jobs": (
            salary["usable_salary_count"]
        )
    }

    notes = list(
        state.get("run_notes") or []
    )

    notes.extend([

        f"Analyzed {len(jobs)} "
        f"unique relevant postings.",

        f"Identified "
        f"{demand['unique_employers']} employers.",

        f"Salary disclosed in "
        f"{salary['disclosed_count']} postings.",

        f"Usable normalized salaries: "
        f"{salary['usable_salary_count']}.",

        f"Skill extraction succeeded for "
        f"{skills['analyzed_postings']} postings.",

        f"Skill processing mode: {mode}."
    ])

    if mode == "parallel_send":

        notes.extend([

            "Parallel batch analysis executed "
            "using LangGraph Send API.",

            f"Total batches: "
            f"{skills['total_batches']}.",

            f"Successful batches: "
            f"{skills['successful_batches']}.",

            f"Partial batches: "
            f"{skills['partial_batches']}.",

            f"Failed batches: "
            f"{skills['failed_batches']}."
        ])

    print(
        "\n--- ANALYSIS COMPLETED ---"
    )

    print(
        f"Processing mode: {mode}"
    )

    return {

        "analysis": analysis,

        "errors": errors,

        "run_notes": notes
    }

def write_brief_node(state: AgentState):

    print("\n--- GENERATING MARKET BRIEF ---")

    brief = generate_market_brief(state, llm)

    report_json = brief.model_dump(mode="json")

    report_markdown = render_markdown(brief)

    print("Structured JSON report generated.")
    print("Markdown report generated.")

    return {
        "report_json": report_json,
        "report_markdown": report_markdown,

        # Compatibility with existing frontend
        "brief": report_json,
        "markdown": report_markdown,

        "errors": brief.run_notes.get("errors", [])
    }

def save_memory_node(
    state: AgentState,
    config: RunnableConfig,
    *,
    store: BaseStore
):

    configurable = config.get(
        "configurable", {}
    )

    user_id = configurable.get("user_id")

    thread_id = configurable.get("thread_id")

    if not (
        user_id
        and thread_id
        and state.get(
            "remember_preferences", False
        )
        and state.get("report_json")
    ):

        return {
            "memory_saved": False
        }

    profile = save_user_memory(
        user_id=user_id,
        state=state,
        thread_id=thread_id,
        store=store
    )

    print(
        "[Memory] Recruiter preferences saved."
    )

    print(
        f"[Memory] Completed requests: "
        f"{profile['completed_requests']}"
    )

    return {

        "memory_saved": True
    }

'''
def build_graph():
    builder = StateGraph(AgentState)
    builder.add_node("intake", intake_node)
    builder.add_node("clarify_user", clarify_node)
    builder.add_node("plan_search", plan_search_node)
    builder.add_node("fetch_postings", fetch_node)
    builder.add_node("broaden_search", broaden_node)
    builder.add_node("analyse_market", analyse_node)
    builder.add_node("write_brief", write_brief_node)
    builder.add_node(
        "clarification_failed",
        clarification_failed_node
    )
    builder.add_node("approve_plan",approve_plan_node)

    builder.add_edge(START, "intake")
    builder.add_conditional_edges("intake", route_after_intake,
                                  {"clarify_user": "clarify_user", "plan_search": "plan_search"})
    #builder.add_edge("clarify_user", "plan_search")
    builder.add_conditional_edges(
    "clarify_user",
    route_after_clarification,
    {
        "plan_search": "plan_search",
        "clarify_user": "clarify_user",
        "clarification_failed": "clarification_failed"
    }
)

    builder.add_edge("clarification_failed", END)
    builder.add_edge("plan_search","approve_plan")

    builder.add_edge("approve_plan", "fetch_postings")
    builder.add_conditional_edges("fetch_postings", route_after_fetch,
                                  {"broaden_search": "broaden_search", "analyse_market": "analyse_market"})
    builder.add_edge("broaden_search", "fetch_postings")
    builder.add_edge("analyse_market", "write_brief")
    builder.add_edge("write_brief", END)
    return builder.compile(checkpointer=MemorySaver())


graph = build_graph()
'''


def build_graph():

    builder = StateGraph(AgentState)

    # ======================================
    # EXISTING NODES
    # ======================================

    builder.add_node(
        "intake",
        intake_node
    )

    builder.add_node(
        "clarify_user",
        clarify_node
    )

    builder.add_node(
        "clarification_failed",
        clarification_failed_node
    )

    builder.add_node(
        "plan_search",
        plan_search_node
    )

    builder.add_node(
        "approve_plan",
        approve_plan_node
    )

    builder.add_node(
        "fetch_postings",
        fetch_node
    )

    builder.add_node(
        "broaden_search",
        broaden_node
    )

    builder.add_node(
        "analyse_market",
        analyse_node
    )

    builder.add_node(
        "write_brief",
        write_brief_node
    )

    builder.add_node(
        "load_memory",
        load_memory_node
    )

    builder.add_node(
        "save_memory",
        save_memory_node
    )

    # ======================================
    # NEW ANALYSIS NODES
    # ======================================

    builder.add_node(
        "sequential_skills",
        sequential_skills_node
    )

    builder.add_node(
        "skill_worker",
        skill_worker_node
    )

    builder.add_node(
        "aggregate_skills",
        aggregate_skills_node
    )

    builder.add_node(
        "finalize_analysis",
        finalize_analysis_node
    )

    # ======================================
    # INTAKE AND CLARIFICATION
    # ======================================



    builder.add_edge(
        START,
        "load_memory"
    )

    builder.add_edge(
        "load_memory",
        "intake"
    )

    builder.add_conditional_edges(
        "intake",
        route_after_intake,
        {
            "clarify_user": "clarify_user",
            "plan_search": "plan_search"
        }
    )

    builder.add_conditional_edges(
        "clarify_user",
        route_after_clarification,
        {
            "plan_search": "plan_search",

            "clarify_user": "clarify_user",

            "clarification_failed": (
                "clarification_failed"
            )
        }
    )

    builder.add_edge(
        "clarification_failed",
        END
    )

    # ======================================
    # SEARCH PLAN APPROVAL
    # ======================================

    builder.add_edge(
        "plan_search",
        "approve_plan"
    )

    builder.add_edge(
        "approve_plan",
        "fetch_postings"
    )

    # ======================================
    # SEARCH AND BROADENING
    # ======================================

    builder.add_conditional_edges(
        "fetch_postings",
        route_after_fetch,
        {
            "broaden_search": "broaden_search",

            "analyse_market": "analyse_market"
        }
    )

    builder.add_edge(
        "broaden_search",
        "fetch_postings"
    )

    # ======================================
    # DYNAMIC SKILL ANALYSIS
    # ======================================

    builder.add_conditional_edges(
        "analyse_market",
        dispatch_skill_batches,
        [
            "sequential_skills",
            "skill_worker"
        ]
    )

    # Sequential path
    builder.add_edge(
        "sequential_skills",
        "finalize_analysis"
    )

    # Parallel fan-in
    builder.add_edge(
        "skill_worker",
        "aggregate_skills"
    )

    builder.add_edge(
        "aggregate_skills",
        "finalize_analysis"
    )

    # ======================================
    # REPORT GENERATION
    # ======================================

    builder.add_edge(
        "finalize_analysis",
        "write_brief"
    )


    builder.add_edge(
        "write_brief",
        "save_memory"
    )

    builder.add_edge(
        "save_memory",
        END
    )

    return builder.compile(
        checkpointer=MemorySaver(),
        store=memory_store
    )


graph = build_graph()