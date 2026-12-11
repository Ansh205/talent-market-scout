
import json
import uuid

from pathlib import Path

from agent import graph

config = {
    "configurable": {
        "thread_id": str(uuid.uuid4())
    }
}

initial_state = {
    "role": "Data Analyst",
    "location": "Bangalore",
    "seniority": "",
    "work_mode": "Any",
    "currency": "INR",
    "postings": [],
    "retry_count": 0,
    "errors": [],
    "run_notes": []
}

print("\n--- STARTING COMPLETE AGENT ---")

result = graph.invoke(
    initial_state,
    config=config
)

if result.get("__interrupt__"):

    print("Unexpected clarification request:")
    print(result["__interrupt__"])

    raise AssertionError(
        "Clear request should not require clarification."
    )

assert "report_json" in result

assert "report_markdown" in result

report = result["report_json"]

print("\n--- FINAL REPORT ---")

print(result["report_markdown"])

# Save the actual complete agent run.

output_dir = Path("samples")
output_dir.mkdir(exist_ok=True)

json_path = output_dir / "clear_request.json"

markdown_path = output_dir / "clear_request.md"

json_path.write_text(
    json.dumps(
        report,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

markdown_path.write_text(
    result["report_markdown"],
    encoding="utf-8"
)

print("\n--- VALIDATION ---")

assert report["role"] == "Data Analyst"

assert report["run_notes"]["retry_count"] <= 2

assert report["demand"]["total_postings"] == len(
    result.get("postings", [])
)

assert report["run_notes"]["search_plan"]

assert report["hiring_outlook"]["classification"] in {
    "Favourable",
    "Competitive",
    "Hard to fill"
}

assert not graph.get_state(config).next

print("No clarification required.")
print("Graph execution completed.")
print("Structured report validated.")
print("JSON saved:", json_path)
print("Markdown saved:", markdown_path)

print("\nEnd-to-end test passed!")
