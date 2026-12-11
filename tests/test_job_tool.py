from agent import search_jobs

test_cases = [
    {
        "query": "Data Analyst",
        "location": "Bangalore",
        "country_code": "in",
        "results_per_page": 10
    },
    {
        "query": "Software Engineer",
        "location": "Austin, Texas",
        "country_code": "us",
        "results_per_page": 10
    }
]

for case in test_cases:

    print("\n" + "=" * 50)

    print("Searching:", case)

    result = search_jobs.invoke(case)

    if result.get("error"):
        print("ERROR:", result["error"])
        continue

    print("API matching count:", result["count"])
    print("Jobs fetched:", len(result["results"]))
    print("Currency:", result["currency"])

    for job in result["results"][:5]:

        print(
            job.get("title"),
            "|",
            job.get("company", {}).get("display_name"),
            "|",
            job.get("location", {}).get("display_name")
        )