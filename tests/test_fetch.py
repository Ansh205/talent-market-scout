
from agent import (
    intake_node,
    plan_search_node,
    fetch_node,
    route_after_fetch,
    broaden_node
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

    print("\n--- FETCHING POSTINGS ---")

    state.update(fetch_node(state))

    print("\n--- FETCH SUMMARY ---")

    print("Raw postings:",
          state.get("raw_postings_count", 0))

    print("Rejected postings:",
          state.get("rejected_postings_count", 0))

    print("Duplicates removed:",
          state.get("duplicate_postings_count", 0))

    print("Unique relevant postings:",
          len(state.get("postings", [])))

    print("Retry count:",
          state.get("retry_count", 0))

    next_node = route_after_fetch(state)

    print("Next node:", next_node)

    if next_node == "analyse_market":
        break

    state.update(broaden_node(state))

print("\n--- FINAL RELEVANT POSTINGS ---")

for job in state.get("postings", [])[:15]:

    print(
        job["title"],
        "|",
        job["company"],
        "|",
        job["location"]
    )

print("\n--- SEARCH HISTORY ---")

for item in state.get("search_history", []):
    print(item)

print("\n--- ERRORS ---")

print(state.get("errors", []))

assert state["retry_count"] <= 2

print("\nRetrieval pipeline test completed.")
