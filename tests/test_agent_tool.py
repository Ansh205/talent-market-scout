
from agent import llm, search_jobs

tool_model = llm.bind_tools([search_jobs])

prompt = """
Find 10 recent Data Analyst jobs in Bangalore, India.

Use the search_jobs tool.

Search for postings from the last 30 days.
"""

response = tool_model.invoke(prompt)

print("\n--- Generated Tool Calls ---")

print(response.tool_calls)

assert response.tool_calls, "No tool call generated"

for call in response.tool_calls:

    if call["name"] != "search_jobs":
        continue

    print("\n--- Tool Arguments ---")
    print(call["args"])

    result = search_jobs.invoke(call["args"])

    if result.get("error"):
        print("ERROR:", result["error"])
        continue

    print("\n--- API Results ---")

    print("Matching jobs:", result["count"])
    print("Fetched jobs:", len(result["results"]))

    for job in result["results"][:5]:
        print(
            job.get("title"),
            "|",
            job.get("company", {}).get("display_name")
        )
