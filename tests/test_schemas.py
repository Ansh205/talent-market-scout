from agent import (
    AgentState,
    SearchPlan,
    BatchSkills,
    Insight,
    MarketBrief
)

print("--- Testing Agent State ---")

state: AgentState = {
    "role": "Data Analyst",
    "location": "Bangalore",
    "seniority": "Entry-level",
    "work_mode": "Any",
    "currency": "INR",
    "postings": [],
    "retry_count": 0,
    "errors": [],
    "run_notes": []
}

print(state)

print("\n--- Testing Search Plan ---")

plan = SearchPlan(
    search_query="Data Analyst",
    title_variants=[
        "Data Analyst",
        "BI Analyst",
        "Business Intelligence Analyst"
    ],
    location="Bangalore",
    target_postings=30,
    date_range_days=30,
    rationale="Search relevant analytics roles."
)

print(plan.model_dump_json(indent=2))

print("\n--- Testing Batch Skills ---")

skills = BatchSkills(
    skills_by_job=[
        ["Python", "SQL", "Power BI"],
        ["Excel", "SQL", "Tableau"]
    ]
)

print(skills.model_dump_json(indent=2))

print("\n--- Testing Insight ---")

insight = Insight(
    finding="SQL is a frequently requested skill.",
    confidence="Medium",
    postings_count=20,
    rationale="SQL appeared in 20 postings."
)

print(insight.model_dump_json(indent=2))

print("\nAll schema tests passed!")