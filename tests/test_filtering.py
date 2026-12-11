from agent import filter_relevant_jobs, _dedupe

state = {
    "role": "Data Analyst",
    "location": "Bangalore",
    "seniority": "",
    "search_plan": {
        "title_variants": [
            "BI Analyst",
            "Reporting Analyst"
        ]
    }
}

jobs = [
    {
        "id": "1",
        "title": "Data Analyst",
        "company": "Google",
        "location": "Bangalore"
    },
    {
        "id": "1",
        "title": "Data Analyst",
        "company": "Google",
        "location": "Bangalore"
    },
    {
        "id": "2",
        "title": "Senior Data Analyst",
        "company": "Amazon",
        "location": "Bangalore"
    },
    {
        "id": "3",
        "title": "Data Engineer",
        "company": "Microsoft",
        "location": "Bangalore"
    },
    {
        "id": "4",
        "title": "BI Analyst",
        "company": "Deloitte",
        "location": "Bangalore"
    },
    {
        "id": "5",
        "title": "Technical Program Manager",
        "company": "Oracle",
        "location": "Bangalore"
    }
]

filtered = filter_relevant_jobs(jobs, state)

unique = _dedupe(filtered)

print("Original postings:", len(jobs))
print("Relevant postings:", len(filtered))
print("Unique relevant postings:", len(unique))

for job in unique:
    print(job["title"], "|", job["company"])

assert len(filtered) == 4
assert len(unique) == 3

print("\nAll filtering tests passed!")