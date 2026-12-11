
import json
import uuid

from pathlib import Path

from langgraph.types import Command

from agent import graph


config = {
    "configurable": {
        "thread_id": str(uuid.uuid4())
    }
}

initial_state = {
    "role": "Engineer",
    "location": "Texas",
    "seniority": "",
    "work_mode": "Any",
    "currency": "USD",
    "postings": [],
    "errors": [],
    "run_notes": []
}

print("\n--- STARTING AMBIGUOUS REQUEST ---")

result = graph.invoke(
    initial_state,
    config=config
)

assert result.get("__interrupt__"), (
    "Expected a clarification interrupt"
)

payload = result["__interrupt__"][0].value

print("\n--- CLARIFICATION QUESTIONS ---")

for index, question in enumerate(
    payload["questions"], start=1
):
    print(f"{index}. {question}")

checkpoint = graph.get_state(config)

print("\nPending node:", checkpoint.next)

print("\n--- SUBMITTING VAGUE ANSWERS ---")

result = graph.invoke(
    Command(resume={
        "role": "Any",
        "location": "Not sure"
    }),
    config=config
)

assert result.get("__interrupt__"), (
    "Vague answers should trigger clarification again"
)

print("Vague answers correctly rejected.")

payload = result["__interrupt__"][0].value

print("\nRemaining questions:")

for question in payload["questions"]:
    print("-", question)

print("\n--- SUBMITTING VALID ANSWERS ---")

result = graph.invoke(
    Command(resume={
        "role": "Software Engineer",
        "location": "Austin, Texas, USA"
    }),
    config=config
)

assert not result.get("__interrupt__")

assert "report_json" in result

assert "report_markdown" in result

report = result["report_json"]

assert report["role"] == "Software Engineer"

assert report["location"] == "Austin, Texas, USA"

assert result["country_code"] == "us"

assert report["compensation"]["currency"] == "USD"

assert result["clarification_attempts"] == 2

assert report["run_notes"]["clarification_history"]

assert not graph.get_state(config).next

print("\n--- FINAL REPORT ---")

print(result["report_markdown"])

output_dir = Path("samples")

output_dir.mkdir(exist_ok=True)

(output_dir / "ambiguous_request.json").write_text(
    json.dumps(
        report,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

(output_dir / "ambiguous_request.md").write_text(
    result["report_markdown"],
    encoding="utf-8"
)

(output_dir / "ambiguous_questions.txt").write_text(
    json.dumps(
        result["clarification_history"],
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

print("\n--- VALIDATION ---")

print("Initial request correctly interrupted.")
print("Vague answers correctly rejected.")
print("Valid answers accepted.")
print("Same thread resumed successfully.")
print("US job market selected.")
print("USD currency verified.")
print("Clarification history preserved.")
print("Sample reports saved.")

print("\nHITL resume test passed!")
