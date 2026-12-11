
from unittest.mock import patch, Mock

import requests

from agent import search_jobs


args = {
    "query": "Data Analyst",
    "location": "Bangalore",
    "country_code": "in",
    "page": 1,
    "results_per_page": 10,
    "max_days_old": 30
}


# Test 1: API rate limit
with patch("agent.requests.get") as mocked_get:

    mocked_get.return_value = Mock(
        status_code=429
    )

    result = search_jobs.invoke(args)

    assert result["results"] == []
    assert "rate limit" in result["error"].lower()

    print("PASS: API rate limit handled")


# Test 2: API server failure
with patch("agent.requests.get") as mocked_get:

    mocked_get.return_value = Mock(
        status_code=500
    )

    result = search_jobs.invoke(args)

    assert result["results"] == []
    assert "500" in result["error"]

    print("PASS: API server failure handled")


# Test 3: Request timeout
with patch(
    "agent.requests.get",
    side_effect=requests.Timeout
):

    result = search_jobs.invoke(args)

    assert result["results"] == []
    assert "timed out" in result["error"].lower()

    print("PASS: Request timeout handled")


# Test 4: Network failure
with patch(
    "agent.requests.get",
    side_effect=requests.ConnectionError
):

    result = search_jobs.invoke(args)

    assert result["results"] == []
    assert "network" in result["error"].lower()

    print("PASS: Network failure handled")


# Test 5: Invalid JSON
with patch("agent.requests.get") as mocked_get:

    response = Mock(status_code=200)

    response.json.side_effect = ValueError(
        "Invalid JSON"
    )

    mocked_get.return_value = response

    result = search_jobs.invoke(args)

    assert result["results"] == []
    assert "json" in result["error"].lower()

    print("PASS: Invalid JSON handled")


print("\nAll API failure tests passed!")
