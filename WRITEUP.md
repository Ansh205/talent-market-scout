# Talent Market Scout — Technical Write-up

**Ansh Bansal | Joveo AI Enablement Intern Technical Assessment**

## Architecture and design decisions

Talent Market Scout converts recruiter requests into structured talent market briefs. I used LangGraph StateGraph to make the workflow explicit and controllable, rather than relying on an unconstrained conversational agent. Typed state carries hiring preferences, search plans, postings, analytical results and execution notes. Gemini generates structured plans, extracts skills and produces report narratives; Pydantic validates outputs. Adzuna supplies live job advertisements through a LangChain tool. Deterministic Python calculations handle demand, compensation and aggregation to reduce numerical hallucinations.

## Human-in-the-loop workflow

Clear requests proceed directly to planning; ambiguous requests pause using `interrupt()` for targeted questions. A second pause allows recruiters to approve or edit the search plan before fetching jobs. `Command(resume=...)` and MemorySaver preserve execution state across pauses using the same thread ID. Conditional routing limits unresolved clarification attempts and search broadening. Separate thread IDs isolate new requests. LangGraph InMemoryStore retains optional recruiter preferences across threads within the current application session, with explicit inputs taking precedence and a clear-memory control.

## Analysis and scalability

Relevant postings are filtered and deduplicated before analysis. Demand statistics summarize posting recency and employers. Compensation statistics use disclosed salaries with known pay periods, normalized to annual amounts in the source currency. Skills are normalized and counted once per posting. For datasets larger than 200 postings, LangGraph Send dispatches batches of 25 to parallel workers, and a state reducer collects results for global aggregation. Concurrency is configurable to accommodate API quotas. The Streamlit interface exposes structured insights, evidence counts, confidence labels, recommendations, run notes and downloadable JSON and Markdown reports.

## Failure handling and limitations

The workflow bounds search broadening to two attempts, handles API failures, retries malformed structured LLM outputs and accounts for failed skill batches. Missing or unverifiable salary data is reported rather than estimated without evidence. Adzuna snippets can underestimate skill frequency; seniority and work-mode filtering are incomplete, and currency conversion is not implemented. Hiring outlook is directional because candidate supply and time-to-fill are unavailable. In-memory preferences do not survive server restarts. Synthetic parallel tests exercise orchestration and aggregation, but do not establish live API speedup.

## Next steps

With more time, I would add authenticated durable memory, stronger relevance and work-mode filters, verified salary-period metadata and currency conversion, candidate-supply evidence, global API rate limiting and live performance benchmarks. These changes would improve analytical reliability and production readiness without changing the core graph design.
