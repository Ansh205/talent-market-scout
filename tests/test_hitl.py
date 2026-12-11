import uuid
from agent import graph

config = {
    "configurable": {
        "thread_id": str(uuid.uuid4())
    }
}

initial_state = {
    "role": "Engineer",
    "location": "Texas",
    "postings": [],
    "retry_count": 0
}

print("--- Starting Agent ---")

result = graph.invoke(
    initial_state,
    config=config
)

if "__interrupt__" in result:

    print("\nAgent paused successfully!")

    payload = result["__interrupt__"][0].value

    print("\nClarification questions:")

    for question in payload["questions"]:
        print("-", question)

    snapshot = graph.get_state(config)

    print("\nCheckpoint state:")
    print(snapshot.values)

    print("\nNext pending node:")
    print(snapshot.next)

else:
    print("ERROR: Agent did not pause.")