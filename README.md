# Talent Market Scout

An AI-powered talent market intelligence agent built for the Joveo AI Enablement Intern technical assessment. It turns hiring requests into evidence-based market briefs using live job advertisements, structured LLM outputs and human-in-the-loop workflows.

## Features

- Hiring request intake and targeted clarification for ambiguous requests.
- Editable search plan with a second human approval pause.
- Live Adzuna job search through a LangChain tool, relevance filtering and deduplication.
- Automatic search broadening, limited to two attempts.
- Demand, employer, compensation and skill analysis.
- Sequential skill extraction for up to 200 postings; dynamic parallel batches using LangGraph Send for larger datasets.
- Structured-output validation and bounded LLM retries.
- Session-scoped cross-thread recruiter preferences using LangGraph InMemoryStore.
- Streamlit interface with JSON and Markdown report downloads.

## Architecture

```mermaid
flowchart TD
    START([START]) --> load[Load memory]
    load --> intake[Intake]
    intake -->|Clear| plan[Plan search]
    intake -->|Ambiguous| clarify[Clarification interrupt]
    clarify -->|Resolved| plan
    clarify -->|Unresolved| clarify
    clarify -->|Limit reached| failed[Clarification failed]
    failed --> END1([END])
    plan --> approve[Plan approval interrupt]
    approve --> fetch[Fetch postings]
    fetch -->|Too few and retries remain| broaden[Broaden search]
    broaden --> fetch
    fetch -->|Enough or retries exhausted| analyse[Demand and compensation]
    analyse -->|200 or fewer| seq[Sequential skills]
    analyse -->|More than 200| workers[Send: parallel skill workers]
    workers --> aggregate[Aggregate skills]
    aggregate --> finalize[Finalize analysis]
    seq --> finalize
    finalize --> report[Write market brief]
    report --> save[Save preferences]
    save --> END2([END])
```

The graph uses a typed state, conditional routing and MemorySaver checkpointing. Both human-in-the-loop pauses resume the same thread through `Command(resume=...)`. Each new request receives a new thread ID. Recruiter preferences are stored separately under a session-specific user namespace.

## Technology stack

Python, LangGraph, LangChain, Gemini, Adzuna API, Pydantic, Streamlit and pandas.

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Fill in `.env` with your own credentials:

```dotenv
GOOGLE_API_KEY=your_google_api_key
GEMINI_MODEL=gemini-3.1-flash-lite
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
MAX_CONCURRENCY=3
```

Never commit `.env` or API credentials. Use the hosting platform's secret configuration for deployment.

```powershell
python -m streamlit run app.py
```

Open the local URL printed in the terminal.

## Usage

1. Enter a role and location, with optional seniority, work mode and currency preferences.
2. Answer clarification questions if the request is ambiguous.
3. Review, edit and approve the proposed search plan.
4. Review the resulting demand, compensation, skills, insights and run notes.
5. Download the JSON or Markdown report.
6. Optionally save or reuse recruiter preferences; clear saved preferences using the memory controls.

Example clear request: **Data Analyst, Bangalore**. Example ambiguous request: **Engineer, Texas**, clarified to **Software Engineer, Austin, Texas, USA**.

## Analysis methodology

Demand is measured using unique relevant postings, posting recency and employer counts. These are sample statistics, not a census of the entire labour market. Compensation uses disclosed salary values with known periods, normalized to annual amounts in the source country's currency. Median and middle-50% estimates are calculated from usable posting-level salary midpoints. Insufficient evidence is reported rather than replaced with invented figures.

Skills are extracted from available descriptions, normalized and counted at most once per posting. For more than 200 postings, Send dispatches batches of 25 to worker nodes. A state reducer collects worker results, and aggregation combines counts and evidence before calculating global frequencies. Failed batches are tracked. Concurrency defaults to three per graph invocation. Demand and compensation are calculated globally rather than averaging batch medians.

Reports contain an executive summary, evidence counts, confidence tags, recommendations, a directional hiring outlook and execution notes. Confidence labels are heuristic, not calibrated probabilities.

## Main files

| File | Responsibility |
|---|---|
| `agent.py` | StateGraph, intake, interrupts, planning, search and orchestration |
| `market_analysis.py` | Demand, compensation and skill analysis |
| `parallel_analysis.py` | Send dispatch, workers and result aggregation |
| `llm_utils.py` | Structured-output retries |
| `memory_manager.py` | Recruiter preference storage, retrieval and deletion |
| `report_generator.py` | Pydantic report schemas and Markdown rendering |
| `app.py` | Streamlit interface |
| `generate_architecture.py` | Architecture diagram generation |
| `samples/` | Example JSON and Markdown reports and clarification history |
| `WRITEUP.md` | Technical design write-up |

## Testing

```powershell
python -m py_compile agent.py app.py market_analysis.py report_generator.py parallel_analysis.py memory_manager.py llm_utils.py
python test_llm_retry.py
python test_plan_approval.py
python test_parallel_analysis.py
python test_long_term_memory.py
```

The parallel test uses synthetic postings and mocked skill extraction to exercise concurrency, aggregation, threshold boundaries and batch failures without consuming live API quota. It is not a benchmark of actual Gemini latency. The memory test exercises separate graph threads, preference precedence, isolation and deletion. Live API availability and actual posting volume vary.

## Sample reports

- [Clear request — Markdown](samples/clear_request.md) / [JSON](samples/clear_request.json)
- [Ambiguous request — Markdown](samples/ambiguous_request.md) / [JSON](samples/ambiguous_request.json)
- [Clarification history](samples/ambiguous_questions.txt)

## Limitations

- Adzuna coverage and search relevance vary by role and geography; a requested posting target is not guaranteed.
- Partial job descriptions can underestimate skill mentions.
- Salary records without a verified period are excluded from normalized statistics; usable salary samples may be small or empty.
- Seniority and work-mode preferences are not fully enforced; currency conversion is not implemented.
- Hiring outlook is directional because candidate supply and time-to-fill data are unavailable.
- Gemini quotas can limit parallel execution; concurrency is not a global rate limiter.
- InMemoryStore supports cross-thread memory in a running process, not durable storage across restarts. The UI uses session-specific identities rather than authenticated accounts.

## Deployment

The Streamlit application can be deployed from the `main` branch using `app.py` as its entry point and `requirements.txt` for dependencies. Configure the API credentials as deployment secrets.

Job data source: [Adzuna](https://www.adzuna.com/).


## Author

Ansh Bansal

BS in Data Science and Applications, IIT Madras

GitHub: https://github.com/Ansh205
