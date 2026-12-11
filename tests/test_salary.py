
from market_analysis import analyze_salaries

jobs = [
    {
        "id": "1",
        "salary_min": 400000,
        "salary_max": 600000,
        "salary_is_predicted": "0",
        "salary_period": "annual"
    },
    {
        "id": "2",
        "salary_min": 50000,
        "salary_max": 70000,
        "salary_is_predicted": "0",
        "salary_period": "monthly"
    },
    {
        "id": "3",
        "salary_min": 1000000,
        "salary_max": 1200000,
        "salary_is_predicted": "1",
        "salary_period": "annual"
    },
    {
        "id": "4",
        "salary_min": None,
        "salary_max": None
    },
    {
        "id": "5",
        "salary_min": 500000,
        "salary_max": 700000,
        "salary_is_predicted": "0"
    }
]

result = analyze_salaries(jobs, "INR")

for key, value in result.items():

    if key != "evidence":
        print(f"{key}: {value}")

assert result["disclosed_count"] == 3

assert result["predicted_count"] == 1

assert result["usable_salary_count"] == 2

assert result["salary_median"] == 610000

assert result["disclosure_share"] == 0.6

assert result["salary_q1"] == 555000

assert result["salary_q3"] == 665000

print("\nAll salary tests passed!")
