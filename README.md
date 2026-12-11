# Talent Market Scout Agent

An AI-powered, human-in-the-loop talent market intelligence agent that transforms hiring requests into structured, evidence-backed market briefs using real job postings.

Built with LangGraph, LangChain, Google Gemini, Adzuna and Streamlit.

## Overview

Recruiters and hiring managers need to understand hiring demand, compensation trends, employer competition and relevant skills before launching recruitment campaigns.

Talent Market Scout automates this research process by gathering real job advertisements, analyzing market evidence and generating structured hiring recommendations.

The agent intelligently identifies ambiguous hiring requests and pauses for clarification before continuing its research.

## Live Demo

[Launch Talent Market Scout](https://talent-market-scout.streamlit.app/)

## Key Features

- Human-in-the-loop clarification using LangGraph interrupts.
- Checkpoint-based execution and thread isolation.
- Dynamic search planning using Google Gemini.
- Real-time job retrieval through the Adzuna Jobs API.
- Job relevance filtering and deduplication.
- Automatic search broadening with a maximum of two retries.
- Demand analysis and identification of top hiring employers.
- Salary normalization and compensation analysis.
- Batched skill extraction and skill synonym normalization.
- Confidence-based market insights.
- Pydantic-validated structured reports.
- Interactive Streamlit dashboard.
- Downloadable JSON and Markdown reports.
- Graceful handling of insufficient data and API failures.

## Technology Stack

| Component | Technology |
|---|---|
| Agent orchestration | LangGraph |
| LLM integration | LangChain |
| Language model | Google Gemini |
| Job data source | Adzuna Jobs API |
| Structured output | Pydantic |
| Frontend | Streamlit |
| Data visualization | Pandas and Streamlit |
| Programming language | Python |
| Checkpointing | LangGraph MemorySaver |

## Architecture

The application uses a typed LangGraph StateGraph with explicit nodes and conditional routing.

View the complete [agent architecture](docs/architecture.md).

### Agent Workflow

1. **Intake:** Accept the hiring role, location and optional preferences.
2. **Clarification:** Determine whether the request is sufficiently specific. Pause ambiguous requests using `interrupt()`.
3. **Search Planning:** Generate relevant job-title variants, geographic parameters, date ranges and retrieval targets.
4. **Job Retrieval:** Use an LLM-bound LangChain tool to retrieve real job advertisements from Adzuna.
5. **Search Broadening:** Broaden the search when insufficient relevant postings are retrieved, with at most two retries.
6. **Market Analysis:** Analyze hiring demand, employers, compensation and observed skills.
7. **Report Generation:** Produce a structured market brief using Pydantic models and export it as JSON and Markdown.

## Human-in-the-Loop

The agent pauses when essential hiring information is ambiguous.

For example:

**Initial request:** Engineer, Texas

**Clarifying questions:**

- What type of engineer are you hiring for?
- Should I search across Texas or focus on a particular city?

The graph pauses using `interrupt()` and preserves its execution state through MemorySaver.

After the user provides answers, execution resumes using `Command(resume=...)` with the same thread ID.

Vague answers trigger additional clarification. The agent terminates gracefully after three unsuccessful clarification attempts.

Each new hiring request receives a unique thread ID to prevent previous requests from affecting new analyses.

## Market Analysis

### Demand

- Number of unique relevant postings.
- Recent posting counts.
- Number of unique employers.
- Top hiring employers.

These metrics describe the retrieved sample rather than the entire labour market.

### Compensation

- Salary disclosure rate.
- Median normalized salary.
- 25th and 75th salary percentiles.
- Recommended compensation range when sufficient verified data is available.

Salary observations are normalized to an annual period when reliable pay-period information exists. Predicted salaries and observations with unverified pay periods are excluded.

### Skills

Job descriptions are processed in batches of 25 postings using the LLM.

Skill mentions are normalized, deduplicated within each posting and aggregated across the retrieved sample.

Skill coverage is reported to communicate the completeness of the extracted evidence.

### Confidence

Confidence levels are assigned using rule-based thresholds based on evidence volume and coverage.

- **High:** Stronger evidence within the retrieved sample.
- **Medium:** Partial or limited evidence.
- **Low:** Insufficient or uncertain evidence.

These confidence levels are heuristic indicators, not statistically calibrated probabilities.

## Installation and Setup

### Prerequisites

- Python 3.10 or newer.
- Google Gemini API key.
- Adzuna application ID and application key.

### 1. Clone the repository

```bash
git clone https://github.com/Ansh205/talent-market-scout.git
cd talent-market-scout
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and provide your own credentials.

```env
GOOGLE_API_KEY=your_google_api_key
GEMINI_MODEL=gemini-3.1-flash-lite
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
```

API credentials must never be committed to version control.

### 5. Run the application

```bash
python -m streamlit run app.py
```

Open http://localhost:8501 in your browser.

## Sample Runs

Two actual execution samples are included in the `samples/` directory.

### Sample 1: Clear Request

**Request:** Data Analyst, Bangalore

The agent directly generated a search plan without requiring clarification.

| Metric | Result |
|---|---:|
| Relevant unique postings | 40 |
| Unique employers | 34 |
| Postings in the last 7 days | 15 |
| Salary disclosure rate | 12.5% |
| Skill coverage | 52.5% |

- [JSON report](samples/clear_request.json)
- [Markdown report](samples/clear_request.md)

### Sample 2: Ambiguous Request

**Initial request:** Engineer, Texas

**Resolved request:** Software Engineer, Austin, Texas, USA

The agent paused for clarification, rejected vague answers and resumed successfully after receiving specific information.

| Metric | Result |
|---|---:|
| Clarification attempts | 2 |
| Relevant unique postings | 50 |
| Unique employers | 26 |
| Postings in the last 7 days | 29 |
| Salary disclosure rate | 12% |
| Skill coverage | 50% |

- [JSON report](samples/ambiguous_request.json)
- [Markdown report](samples/ambiguous_request.md)
- [Clarification history](samples/ambiguous_questions.txt)

Sample results represent the data retrieved at execution time. Future runs may produce different results.

## Testing and Robustness

The application has been tested for:

- Clear and ambiguous hiring requests.
- Vague clarification answers.
- Same-thread checkpoint resumption.
- Independent hiring-request threads.
- Job relevance filtering and deduplication.
- Bounded search retries.
- Salary normalization using synthetic test cases.
- API rate limits, network errors and timeouts.
- Insufficient job postings.
- Structured report generation and downloads.

## Known Limitations

- Adzuna provides partial job descriptions, which can reduce skill extraction coverage.
- Salary-period metadata is not consistently available. Both included sample runs contain disclosed salaries but no observations with verified normalization periods.
- Salary reports use the source country's currency. Currency conversion is not currently implemented.
- Seniority and work-mode preferences are accepted but are not comprehensively enforced.
- Retrieved job postings represent a sample rather than a complete market census.
- Hiring outlook is directional because candidate supply and time-to-fill data are unavailable.
- LLM-generated narratives and skill extraction may contain inaccuracies.
- MemorySaver provides in-memory checkpointing, so execution state does not persist across server restarts.
- Skill batches are processed sequentially rather than in parallel.

## Future Improvements

- More comprehensive job relevance and preference filtering.
- Additional job data sources and verified salary benchmarks.
- Currency conversion and improved compensation metadata.
- Parallel batch analysis using LangGraph Send.
- Persistent checkpoint storage.
- Long-term user preference memory.
- Stronger evidence validation for generated narratives.

## Data Source

Job advertisements are retrieved using the [Adzuna Jobs API](https://developer.adzuna.com/).

## Author

Ansh Bansal

BS in Data Science and Applications, IIT Madras

GitHub: https://github.com/Ansh205
