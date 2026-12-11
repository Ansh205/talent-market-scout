
import json

from agent import llm

from report_generator import (
    generate_market_brief,
    render_markdown,
    calculate_confidence
)

with open(
    "analysis_output.json",
    "r",
    encoding="utf-8"
) as file:

    analysis = json.load(file)

state = {
    "role": "Data Analyst",
    "location": "Bangalore",
    "seniority": "",
    "work_mode": "Any",
    "analysis": analysis,

    "raw_postings_count": 63,
    "rejected_postings_count": 22,
    "duplicate_postings_count": 1,
    "retry_count": 0,

    "errors": [],
    "questions": [],
    "answers": {}
}

print("\n--- CONFIDENCE ---")

print(calculate_confidence(analysis))

brief = generate_market_brief(state, llm)

with open(
    "market_brief.json",
    "w",
    encoding="utf-8"
) as file:

    file.write(
        brief.model_dump_json(indent=2)
    )

markdown = render_markdown(brief)

with open(
    "market_brief.md",
    "w",
    encoding="utf-8"
) as file:

    file.write(markdown)

print(markdown)

assert brief.demand["total_postings"] == 40

assert brief.compensation["disclosed_count"] == 5

assert brief.hiring_outlook.classification in {
    "Favourable",
    "Competitive",
    "Hard to fill"
}

print("\nReport generation test passed!")
