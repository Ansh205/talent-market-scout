import json

with open(
    "analysis_output.json",
    "r",
    encoding="utf-8"
) as file:
    analysis = json.load(file)

skills = analysis["skills_analysis"]

for key in [
    "postings_with_skills",
    "empty_skill_postings",
    "skill_coverage",
    "source_description_type",
    "limitations"
]:
    print(key, ":", skills.get(key, "MISSING"))