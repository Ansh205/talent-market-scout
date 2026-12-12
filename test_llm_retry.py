from unittest.mock import Mock, patch

from pydantic import BaseModel

from llm_utils import invoke_structured


class TestOutput(BaseModel):

    role: str
    count: int


# Test 1: Recover from malformed responses

mock_llm = Mock()

structured = (
    mock_llm.with_structured_output.return_value
)

structured.invoke.side_effect = [

    # Invalid response 1
    {"role": "Data Analyst"},

    # Invalid response 2
    {
        "role": "Data Analyst",
        "count": "invalid"
    },

    # Valid response
    {
        "role": "Data Analyst",
        "count": 50
    }
]

with patch("llm_utils.time.sleep"):

    result = invoke_structured(
        llm=mock_llm,
        schema=TestOutput,
        prompt="Generate test output",
        max_attempts=3
    )

assert result.role == "Data Analyst"
assert result.count == 50
assert structured.invoke.call_count == 3

print("\nTEST 1 PASSED: Malformed output recovered.")


# Test 2: All attempts fail

structured.invoke.reset_mock()

structured.invoke.side_effect = [
    None,
    None,
    None
]

with patch("llm_utils.time.sleep"):

    try:

        invoke_structured(
            llm=mock_llm,
            schema=TestOutput,
            prompt="Generate test output",
            max_attempts=3
        )

        raise AssertionError(
            "Expected RuntimeError was not raised."
        )

    except RuntimeError:

        assert structured.invoke.call_count == 3

        print(
            "TEST 2 PASSED: Retry limit respected."
        )


# Test 3: Valid first response

structured.invoke.reset_mock()

structured.invoke.side_effect = None

structured.invoke.return_value = {
    "role": "Software Engineer",
    "count": 40
}

result = invoke_structured(
    llm=mock_llm,
    schema=TestOutput,
    prompt="Generate test output"
)

assert result.count == 40
assert structured.invoke.call_count == 1

print(
    "TEST 3 PASSED: No unnecessary retries."
)

print("\nALL RETRY TESTS PASSED.")