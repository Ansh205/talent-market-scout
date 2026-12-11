from agent import plan_search_node

test_cases = [
    {
        "role": "Data Analyst",
        "location": "Bangalore"
    },
    {
        "role": "Software Engineer",
        "location": "Austin, Texas"
    }
]

for case in test_cases:

    print("\n" + "=" * 50)

    print("Input:", case)

    result = plan_search_node(case)

    print("\nGenerated search plan:")

    for key, value in result["search_plan"].items():
        print(f"{key}: {value}")