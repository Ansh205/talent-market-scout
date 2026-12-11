from agent import search_jobs
from statistics import mean

result = search_jobs.invoke({
    "query": "Data Analyst",
    "location": "Bangalore",
    "country_code": "in",
    "results_per_page": 50,
    "max_days_old": 30
})

if result.get("error"):
    print(result["error"])
    raise SystemExit(1)

jobs = result.get("results", [])

lengths = [
    len(job.get("description") or "")
    for job in jobs
]

print("\n--- DESCRIPTION QUALITY ---")

print("Total postings:", len(jobs))
print("Minimum length:", min(lengths, default=0))
print("Maximum length:", max(lengths, default=0))
print("Average length:", mean(lengths) if lengths else 0)

print("\n--- SKILL KEYWORD INSPECTION ---")

keywords = [
    "Python",
    "SQL",
    "Power BI",
    "Excel",
    "Tableau",
    "Statistics"
]

for keyword in keywords:

    count = sum(
        keyword.lower() in (
            job.get("description") or ""
        ).lower()
        for job in jobs
    )

    print(f"{keyword}: {count} postings")

print("\n--- SAMPLE DESCRIPTIONS ---")

for job in jobs[:5]:

    print("\nTitle:", job.get("title"))

    print(
        "Description:",
        job.get("description")
    )

print("\n--- SALARY METADATA ---")

for job in jobs:

    if job.get("salary_min") or job.get("salary_max"):

        print({
            "title": job.get("title"),
            "salary_min": job.get("salary_min"),
            "salary_max": job.get("salary_max"),
            "salary_is_predicted":
                job.get("salary_is_predicted"),
            "salary_period": job.get("salary_period"),
            "description": job.get("description")
        })