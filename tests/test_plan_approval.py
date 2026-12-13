import uuid

from unittest.mock import patch

from langgraph.types import Command

import agent


def mock_plan(state):

    plan = {
        "search_query": state["role"],

        "title_variants": [
            state["role"]
        ],

        "location": state["location"],

        "country_code": "in",

        "currency": "INR",

        "target_postings": 50,

        "date_range_days": 30,

        "rationale": "Test search plan."
    }

    if "texas" in state["location"].lower():

        plan["country_code"] = "us"
        plan["currency"] = "USD"

    return {
        "search_plan": plan,
        "search_query": plan["search_query"],
        "country_code": plan["country_code"],
        "source_currency": plan["currency"]
    }


def mock_fetch(state):

    assert state["plan_approved"] is True

    assert state["search_query"] == (
        state["approved_search_plan"]["search_query"]
    )

    return {
        "postings": [],
        "retry_count": 2
    }


def mock_analyse(state):

    return {
        "analysis": {}
    }


def mock_report(state):

    return {
        "report_json": {
            "role": state["role"],
            "plan_approved": state["plan_approved"],
            "approved_plan": (
                state["approved_search_plan"]
            )
        },

        "report_markdown": "Test report"
    }


with (
    patch.object(
        agent,
        "plan_search_node",
        side_effect=mock_plan
    ),

    patch.object(
        agent,
        "fetch_node",
        side_effect=mock_fetch
    ) as fetch_mock,

    patch.object(
        agent,
        "analyse_node",
        side_effect=mock_analyse
    ),

    patch.object(
        agent,
        "write_brief_node",
        side_effect=mock_report
    )
):

    graph = agent.build_graph()

    # ======================================
    # TEST 1: CLEAR REQUEST
    # ======================================

    config = {
        "configurable": {
            "thread_id": str(uuid.uuid4())
        }
    }

    result = graph.invoke(
        {
            "role": "Data Analyst",
            "location": "Bangalore"
        },
        config=config
    )

    payload = result["__interrupt__"][0].value

    assert payload["type"] == "plan_approval"

    assert fetch_mock.call_count == 0

    print(
        "TEST 1 PASSED: Clear request paused "
        "before fetching."
    )

    # ======================================
    # TEST 2: EDIT AND APPROVE
    # ======================================

    result = graph.invoke(
        Command(resume={
            "approved": True,

            "edits": {
                "search_query": "BI Analyst",
                "title_variants": [
                    "Data Analyst",
                    "BI Analyst"
                ],
                "date_range_days": 60,
                "target_postings": 250
            }
        }),
        config=config
    )

    assert result["plan_approved"] is True

    assert result["search_query"] == "BI Analyst"

    assert (
        result["approved_search_plan"]
        ["date_range_days"] == 60
    )

    assert (
        result["approved_search_plan"]
        ["target_postings"] == 250
    )

    assert (
        result["original_search_plan"]
        ["search_query"] == "Data Analyst"
    )

    assert fetch_mock.call_count == 1

    assert "report_json" in result

    assert not graph.get_state(config).next

    print(
        "TEST 2 PASSED: Edited plan approved "
        "and execution resumed."
    )

    # ======================================
    # TEST 3: AMBIGUOUS REQUEST
    # ======================================

    config = {
        "configurable": {
            "thread_id": str(uuid.uuid4())
        }
    }

    result = graph.invoke(
        {
            "role": "Engineer",
            "location": "Texas"
        },
        config=config
    )

    assert (
        result["__interrupt__"][0].value["type"]
        == "clarification"
    )

    assert fetch_mock.call_count == 1

    result = graph.invoke(
        Command(resume={
            "role": "Software Engineer",
            "location": "Austin, Texas, USA"
        }),
        config=config
    )

    assert (
        result["__interrupt__"][0].value["type"]
        == "plan_approval"
    )

    assert fetch_mock.call_count == 1

    print(
        "TEST 3 PASSED: Both HITL pauses "
        "occurred in the correct order."
    )

    # ======================================
    # TEST 4: APPROVE WITHOUT EDITS
    # ======================================

    result = graph.invoke(
        Command(resume={
            "approved": True,
            "edits": {}
        }),
        config=config
    )

    assert result["plan_approved"] is True

    assert result["role"] == "Software Engineer"

    assert "report_json" in result

    assert fetch_mock.call_count == 2

    assert not graph.get_state(config).next

    print(
        "TEST 4 PASSED: Original plan approved "
        "and report generated."
    )


print("\nALL PLAN APPROVAL TESTS PASSED.")