
import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.tools import tool
from pydantic import BaseModel

load_dotenv(override=True)

# Initialize Gemini
llm = ChatGoogleGenerativeAI(
    model=os.getenv(
        "GEMINI_MODEL",
        "gemini-3.1-flash-lite"
    ),
    google_api_key=os.getenv("GOOGLE_API_KEY"),
    temperature=0,
    max_retries=2
)

# ---------------------------------------
# TEST 1: Basic LLM response
# ---------------------------------------

print("\n--- TEST 1: Basic LLM Response ---")

response = llm.invoke(
    "Explain what a Data Analyst does in one sentence."
)

print(response.content)


# ---------------------------------------
# TEST 2: Pydantic structured output
# ---------------------------------------

print("\n--- TEST 2: Structured Output ---")

class HiringRequest(BaseModel):
    role: str
    location: str
    skills: list[str]


structured_llm = llm.with_structured_output(
    HiringRequest
)

result = structured_llm.invoke(
    "I want to hire a Data Analyst in Bangalore "
    "with Python, SQL and Power BI skills."
)

print(result.model_dump_json(indent=2))


# ---------------------------------------
# TEST 3: Tool calling
# ---------------------------------------

print("\n--- TEST 3: Tool Calling ---")

@tool
def search_jobs(role: str, location: str) -> str:
    """Search for jobs based on role and location."""

    return f"Searching for {role} jobs in {location}"


llm_with_tools = llm.bind_tools([search_jobs])

response = llm_with_tools.invoke(
    "Use the search_jobs tool to find "
    "Data Analyst jobs in Bangalore."
)

print("Tool calls:", response.tool_calls)

assert response.tool_calls, "No tool call generated"

for call in response.tool_calls:
    result = search_jobs.invoke(call["args"])
    print("Tool result:", result)


print("\nAll three Gemini tests passed!")
