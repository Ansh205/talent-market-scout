from agent import intake_node, route_after_intake

test_cases = [
    {
        "role": "Data Analyst",
        "location": "Bangalore"
    },
    {
        "role": "Engineer",
        "location": "Texas"
    },
    {
        "role": "Machine Learning Engineer",
        "location": "Mumbai"
    },
    {
        "role": "",
        "location": ""
    }
]

for case in test_cases:

    print("\n" + "=" * 50)
    print("Input:", case)

    result = intake_node(case)

    state = {
        **case,
        **result
    }

    print("Is clear:", state["is_clear"])
    print("Questions:", state["questions"])
    print("Next node:", route_after_intake(state))