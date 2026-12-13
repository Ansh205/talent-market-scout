import uuid

from langgraph.graph import (
    StateGraph,
    START,
    END
)

from langgraph.store.memory import InMemoryStore
from langgraph.checkpoint.memory import MemorySaver

import agent

from memory_manager import (
    get_user_memory,
    clear_user_memory
)


# Isolated store for testing.
test_store = InMemoryStore()


# ==========================================
# MOCK REPORT GENERATION
# ==========================================

def mock_report_node(state):

    return {

        "report_json": {
            "role": state.get("role"),
            "location": state.get("location")
        }
    }


# ==========================================
# BUILD MEMORY TEST GRAPH
# ==========================================

builder = StateGraph(agent.AgentState)

builder.add_node(
    "load_memory",
    agent.load_memory_node
)

builder.add_node(
    "write_brief",
    mock_report_node
)

builder.add_node(
    "save_memory",
    agent.save_memory_node
)

builder.add_edge(
    START,
    "load_memory"
)

builder.add_edge(
    "load_memory",
    "write_brief"
)

builder.add_edge(
    "write_brief",
    "save_memory"
)

builder.add_edge(
    "save_memory",
    END
)

graph = builder.compile(
    checkpointer=MemorySaver(),
    store=test_store
)


# ==========================================
# HELPER FUNCTION
# ==========================================

def run_request(user_id, state):

    config = {

        "configurable": {

            "user_id": user_id,

            "thread_id": str(uuid.uuid4())
        }
    }

    return graph.invoke(
        state,
        config=config
    )


user_a = str(uuid.uuid4())

user_b = str(uuid.uuid4())


# ==========================================
# TEST 1: SAVE FIRST REQUEST
# ==========================================

result = run_request(

    user_a,

    {

        "role": "Data Analyst",

        "location": "Bangalore",

        "seniority": "Entry-level",

        "work_mode": "Remote",

        "currency": "INR",

        "use_memory": True,

        "remember_preferences": True
    }
)

assert result["memory_loaded"] is False

assert result["memory_saved"] is True

profile = get_user_memory(
    user_a,
    test_store
)

assert (
    profile["preferred_location"]
    == "Bangalore"
)

assert profile["completed_requests"] == 1

print(
    "TEST 1 PASSED: First request saved."
)


# ==========================================
# TEST 2: REUSE ACROSS NEW THREAD
# ==========================================

result = run_request(

    user_a,

    {

        "role": "Machine Learning Engineer",

        "location": "",

        "seniority": "",

        "work_mode": "",

        "currency": "",

        "use_memory": True,

        "remember_preferences": True
    }
)

assert result["memory_loaded"] is True

assert result["location"] == "Bangalore"

assert result["seniority"] == "Entry-level"

assert result["work_mode"] == "Remote"

assert result["currency"] == "INR"

assert (
    result["role"]
    == "Machine Learning Engineer"
)

assert len(
    result["memory_applied_fields"]
) == 4

print(
    "TEST 2 PASSED: Preferences reused "
    "across separate graph threads."
)


# ==========================================
# TEST 3: EXPLICIT INPUT OVERRIDES MEMORY
# ==========================================

result = run_request(

    user_a,

    {

        "role": "Data Scientist",

        "location": "Mumbai",

        "seniority": "Senior",

        "work_mode": "Any",

        "currency": "Auto",

        "use_memory": True,

        "remember_preferences": True
    }
)

assert result["location"] == "Mumbai"

assert result["seniority"] == "Senior"

assert result["work_mode"] == "Any"

assert result["currency"] == "Auto"

assert result["memory_applied_fields"] == {}

print(
    "TEST 3 PASSED: Explicit preferences "
    "take priority."
)


# ==========================================
# TEST 4: USER ISOLATION
# ==========================================

result = run_request(

    user_b,

    {

        "role": "Software Engineer",

        "location": "",

        "use_memory": True,

        "remember_preferences": False
    }
)

assert result["memory_loaded"] is False

assert result["location"] == ""

assert get_user_memory(
    user_b,
    test_store
) == {}

print(
    "TEST 4 PASSED: User memory isolated."
)


# ==========================================
# TEST 5: DISABLE MEMORY
# ==========================================

result = run_request(

    user_a,

    {

        "role": "Business Analyst",

        "location": "",

        "use_memory": False,

        "remember_preferences": False
    }
)

assert result["memory_loaded"] is False

assert result["memory_saved"] is False

assert result["location"] == ""

profile = get_user_memory(
    user_a,
    test_store
)

assert profile["completed_requests"] == 3

print(
    "TEST 5 PASSED: Memory controls respected."
)


# ==========================================
# TEST 6: DELETE MEMORY
# ==========================================

clear_user_memory(
    user_a,
    test_store
)

assert get_user_memory(
    user_a,
    test_store
) == {}

result = run_request(

    user_a,

    {

        "role": "Data Engineer",

        "location": "",

        "use_memory": True,

        "remember_preferences": False
    }
)

assert result["memory_loaded"] is False

assert result["location"] == ""

print(
    "TEST 6 PASSED: Memory cleared."
)


print(
    "\nALL LONG-TERM MEMORY TESTS PASSED."
)