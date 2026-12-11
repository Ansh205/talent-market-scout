# Talent Market Scout Agent — Technical Write-up

**Author:** Ansh Bansal

## 1. Architecture and Design Decisions

I built Talent Market Scout using LangGraph and LangChain to convert hiring requests into structured market intelligence briefs using real job postings from the Adzuna API.

I chose LangGraph because the workflow requires explicit state management, conditional decisions and the ability to pause and resume execution. The graph separates intake, clarification, search planning, job retrieval, search broadening, market analysis and report generation into independent nodes.

A typed AgentState stores hiring preferences, clarification history, search parameters, retrieved postings, retry counters, analysis results and execution notes.

Google Gemini is used for search planning, tool calling, skill extraction and report narratives. Numerical calculations such as posting counts, salary percentiles and skill frequencies are handled programmatically to reduce numerical hallucinations. Pydantic models enforce the structure of the final report.

## 2. Human-in-the-Loop

The agent checks whether the role and location are sufficiently specific before performing a search. Ambiguous requests trigger an interrupt containing targeted clarification questions.

LangGraph MemorySaver preserves the execution state, and Command(resume=...) continues the interrupted workflow using the same thread ID. Vague answers trigger additional clarification, with a maximum of three unsuccessful attempts.

Every new hiring request receives a unique thread ID to isolate execution states. Clear requests bypass clarification and proceed directly to search planning.

## 3. Failure Modes and Limitations

The agent handles insufficient postings through a bounded search-broadening loop. API failures are captured and reported rather than exposing credentials or crashing unnecessarily.

One major limitation is incomplete source data. Adzuna returns partial job descriptions and does not consistently provide verified salary-period metadata. Although the salary normalization logic supports multiple pay periods, neither included sample contains sufficient verified salary observations to produce a reliable compensation range.

Skill extraction may miss requirements absent from description snippets. Seniority and work-mode filtering are incomplete, and currency conversion is not implemented.

Hiring outlook is a directional assessment rather than a verified measurement of hiring difficulty because the available data does not include candidate supply or time-to-fill metrics. Confidence thresholds are heuristic, and LLM-generated narratives may still contain inaccuracies.

## 4. Future Improvements

With additional time, I would integrate supplementary job and salary data sources, improve preference-based filtering, strengthen evidence validation and introduce parallel batch processing using LangGraph Send.

I would also replace in-memory checkpointing with persistent storage and introduce long-term user preference memory.

My main priority in this implementation was to deliver a working, explainable agent with reliable human-in-the-loop execution, bounded retries and transparent reporting of data limitations rather than adding unnecessary complexity.
