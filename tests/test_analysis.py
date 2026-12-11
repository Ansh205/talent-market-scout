
import json

from agent import (
    intake_node,
    plan_search_node,
    fetch_node,
    route_after_fetch,
    broaden_node,
    analyse_node
)

state = {
    "role": "Data Analyst",
    "location": "Bangalore",
    "seniority": "",
    "work_mode": "Any"
}

state.update(intake_node(state))

print("\n--- SEARCH PLANNING ---")

state.update(plan_search_node(state))

print(state["search_plan"])

while True:

    state.update(fetch_node(state))

    if route_after_fetch(state) == "analyse_market":
        break

    state.update(broaden_node(state))

jobs = state.get("postings", [])

print("\n--- RAW SALARY INSPECTION ---")

for job in jobs[:10]:

    print({
        "title": job.get("title"),
        "salary_min": job.get("salary_min"),
        "salary_max": job.get("salary_max"),
        "salary_is_predicted":
            job.get("salary_is_predicted"),
        "salary_period": job.get("salary_period")
    })

state.update(analyse_node(state))

analysis = state["analysis"]

print("\n--- DEMAND ANALYSIS ---")

demand = analysis["demand"]

for key, value in demand.items():

    if key != "top_employers":
        print(f"{key}: {value}")

print("\nTop employers:")

for employer in demand["top_employers"]:

    print(
        employer["company"],
        "|",
        employer["posting_count"]
    )

print("\n--- COMPENSATION ANALYSIS ---")

salary = analysis["compensation"]

for key, value in salary.items():

    if key not in {
        "evidence",
        "salary_values",
        "assumptions"
    }:

        print(f"{key}: {value}")

print("\n--- SKILLS ANALYSIS ---")

skills = analysis["skills_analysis"]

print("Postings with skills:",
      skills["postings_with_skills"])

print("Empty skill postings:",
      skills["empty_skill_postings"])

print("Skill coverage:",
      skills["skill_coverage"] * 100, "%")

print(
    "Successfully analyzed:",
    skills["analyzed_postings"]
)

print(
    "Failed postings:",
    skills["failed_postings"]
)

for item in skills["top_skills"]:

    print(
        item["skill"],
        "| Count:", item["count"],
        "| Percentage:", item["percentage"]
    )

print("\n--- ERRORS ---")

print(state.get("errors", []))

with open(
    "analysis_output.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        analysis,
        file,
        indent=2,
        ensure_ascii=False
    )

print("\nAnalysis saved to analysis_output.json")

assert demand["total_postings"] == len(jobs)

assert skills["analyzed_postings"] <= len(jobs)

assert salary["usable_salary_count"] <= len(jobs)

assert all(
    item["count"] <= skills["analyzed_postings"]
    for item in skills["top_skills"]
)

print("\nMarket analysis test completed!")
