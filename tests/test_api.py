import os
import requests
from dotenv import load_dotenv

load_dotenv(override=True)

APP_ID = os.getenv("ADZUNA_APP_ID", "").strip()
APP_KEY = os.getenv("ADZUNA_APP_KEY", "").strip()

# Verify credentials without exposing secrets
print("App ID loaded:", bool(APP_ID))
print("App Key loaded:", bool(APP_KEY))

if not APP_ID or not APP_KEY:
    print("ERROR: Check your .env file.")
    exit(1)

test_cases = [
    ("in", "Bangalore"),
    ("us", "New York"),
    ("gb", "London")
]

for country, location in test_cases:

    print("\n" + "=" * 50)
    print(f"Testing: {country} - {location}")

    url = (
        f"https://api.adzuna.com/v1/api/jobs/"
        f"{country}/search/1"
    )

    params = {
        "app_id": APP_ID,
        "app_key": APP_KEY,
        "results_per_page": 10,
        "what": "data analyst",
        "where": location,
        "content-type": "application/json"
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers={"Accept": "application/json"},
            timeout=30
        )

        print("Status:", response.status_code)
        print("Content Type:", response.headers.get("Content-Type"))

        if response.status_code != 200:
            error = response.text.replace(
                APP_KEY, "[REDACTED]"
            ).replace(APP_ID, "[REDACTED]")

            print("Error response:", error[:1000])
            continue

        data = response.json()

        print("Total available jobs:", data.get("count"))
        print("Jobs fetched:", len(data.get("results", [])))

        for job in data.get("results", [])[:3]:
            print(
                job.get("title"),
                "|",
                job.get("company", {}).get("display_name")
            )

    except requests.exceptions.JSONDecodeError:
        print("API returned an invalid JSON response.")

    except requests.exceptions.RequestException as e:
        print("Network error:", type(e).__name__)