import time
import math
import threading

from unittest.mock import patch

from langgraph.graph import (
    StateGraph,
    START,
    END
)

import agent

from parallel_analysis import (
    BATCH_SIZE,
    dispatch_skill_batches
)


# ==========================================
# GENERATE SYNTHETIC JOB POSTINGS
# ==========================================

def generate_jobs(count):

    jobs = []

    for i in range(count):

        jobs.append({

            "id": str(i),

            "title": "Data Analyst",

            "company": f"Company {i % 20}",

            "location": "Bangalore",

            "description": (
                "Experience with Python, "
                "SQL and Power BI required."
            ),

            "salary_min": 500000,

            "salary_max": 800000,

            "salary_is_predicted": "0",

            "salary_period": "annual",

            "url": (
                f"https://example.com/job/{i}"
            )
        })

    return jobs


# ==========================================
# MOCK SKILL EXTRACTION
# ==========================================

def mock_analyze_skills(
    llm,
    jobs,
    batch_size=25,
    top_n=20
):

    count = len(jobs)

    skills = [
        "Python",
        "SQL",
        "Power BI"
    ]

    return {

        "total_postings": count,

        "analyzed_postings": count,

        "failed_postings": 0,

        "batch_size": batch_size,

        "top_skills": [

            {

                "skill": skill,

                "count": count,

                "percentage": 100.0,

                "evidence": [

                    {

                        "job_id": job["id"],

                        "title": job["title"],

                        "company": job["company"],

                        "url": job["url"]
                    }

                    for job in jobs
                ]
            }

            for skill in skills
        ],

        "errors": [],

        "postings_with_skills": count,

        "empty_skill_postings": 0,

        "skill_coverage": (
            1.0 if count else 0.0
        ),

        "source_description_type": "snippet",

        "limitations": [
            "Synthetic test data."
        ]
    }


# ==========================================
# TRACK ACTUAL CONCURRENCY
# ==========================================

lock = threading.Lock()

active_workers = 0

peak_workers = 0


def timed_mock(
    llm,
    jobs,
    batch_size=25,
    top_n=20
):

    global active_workers
    global peak_workers

    with lock:

        active_workers += 1

        peak_workers = max(
            peak_workers,
            active_workers
        )

    try:

        # Simulate LLM latency.
        time.sleep(0.25)

        return mock_analyze_skills(
            llm,
            jobs,
            batch_size,
            top_n
        )

    finally:

        with lock:

            active_workers -= 1


# ==========================================
# BUILD ANALYSIS TEST GRAPH
# ==========================================

def build_test_graph():

    builder = StateGraph(
        agent.AgentState
    )

    builder.add_node(
        "analyse_market",
        agent.analyse_node
    )

    builder.add_node(
        "sequential_skills",
        agent.sequential_skills_node
    )

    builder.add_node(
        "skill_worker",
        agent.skill_worker_node
    )

    builder.add_node(
        "aggregate_skills",
        agent.aggregate_skills_node
    )

    builder.add_node(
        "finalize_analysis",
        agent.finalize_analysis_node
    )

    builder.add_edge(
        START,
        "analyse_market"
    )

    builder.add_conditional_edges(
        "analyse_market",
        dispatch_skill_batches,
        [
            "sequential_skills",
            "skill_worker"
        ]
    )

    builder.add_edge(
        "sequential_skills",
        "finalize_analysis"
    )

    builder.add_edge(
        "skill_worker",
        "aggregate_skills"
    )

    builder.add_edge(
        "aggregate_skills",
        "finalize_analysis"
    )

    builder.add_edge(
        "finalize_analysis",
        END
    )

    return builder.compile()


def run_analysis(
    graph,
    count,
    concurrency=3
):

    return graph.invoke(

        {

            "postings": generate_jobs(count),

            "source_currency": "INR",

            "errors": [],

            "run_notes": [],

            "skill_batch_results": []
        },

        config={
            "max_concurrency": concurrency
        }
    )


# ==========================================
# TEST 1: 250 POSTINGS
# ==========================================

with patch(
    "parallel_analysis.analyze_skills",
    side_effect=timed_mock
):

    graph = build_test_graph()

    start = time.perf_counter()

    result = run_analysis(
        graph,
        count=250,
        concurrency=3
    )

    parallel_time = (
        time.perf_counter() - start
    )

    skills = result[
        "analysis"
    ]["skills_analysis"]

    assert (
        result["analysis_mode"]
        == "parallel_send"
    )

    assert skills["total_batches"] == 10

    assert skills["successful_batches"] == 10

    assert skills["analyzed_postings"] == 250

    assert skills["failed_postings"] == 0

    assert skills["failed_batches"] == 0

    assert skills["skill_coverage"] == 1.0

    for skill in skills["top_skills"]:

        assert skill["count"] == 250

        assert skill["percentage"] == 100.0

        assert len(skill["evidence"]) == 250

        assert len({
            item["job_id"]
            for item in skill["evidence"]
        }) == 250

    assert (
        result["analysis"]["demand"]
        ["total_postings"] == 250
    )

    assert (
        result["analysis"]["compensation"]
        ["usable_salary_count"] == 250
    )

    assert 1 < peak_workers <= 3

    print(
        "\nTEST 1 PASSED: "
        "250 postings processed correctly."
    )

    print(
        f"Peak concurrent workers: "
        f"{peak_workers}"
    )


# ==========================================
# TEST 2: PERFORMANCE COMPARISON
# ==========================================

peak_workers = 0

with patch(
    "parallel_analysis.analyze_skills",
    side_effect=timed_mock
):

    start = time.perf_counter()

    result = run_analysis(
        graph,
        count=250,
        concurrency=1
    )

    serial_time = (
        time.perf_counter() - start
    )

    assert peak_workers == 1

    print(
        "\nTEST 2 PASSED: "
        "Concurrency configuration respected."
    )

    print(
        f"Single-worker time: "
        f"{serial_time:.2f}s"
    )

    print(
        f"Parallel time: "
        f"{parallel_time:.2f}s"
    )

    print(
        f"Observed synthetic speedup: "
        f"{serial_time / parallel_time:.2f}x"
    )


# ==========================================
# TEST 3: SMALL DATASET
# ==========================================

with patch(
    "agent.analyze_skills",
    side_effect=mock_analyze_skills
):

    result = run_analysis(
        graph,
        count=50
    )

    assert (
        result["analysis_mode"]
        == "sequential"
    )

    assert (
        result["analysis"]["skills_analysis"]
        ["analyzed_postings"] == 50
    )

    print(
        "\nTEST 3 PASSED: "
        "Small dataset uses sequential analysis."
    )


# ==========================================
# TEST 4: FAILED PARALLEL BATCH
# ==========================================

def failing_mock(
    llm,
    jobs,
    batch_size=25,
    top_n=20
):

    # Simulate failure in batch 3.
    if jobs and jobs[0]["id"] == "50":

        raise RuntimeError(
            "Simulated API failure"
        )

    return mock_analyze_skills(
        llm,
        jobs,
        batch_size,
        top_n
    )


with patch(
    "parallel_analysis.analyze_skills",
    side_effect=failing_mock
):

    result = run_analysis(
        graph,
        count=250
    )

    skills = result[
        "analysis"
    ]["skills_analysis"]

    assert skills["total_batches"] == 10

    assert skills["successful_batches"] == 9

    assert skills["failed_batches"] == 1

    assert skills["analyzed_postings"] == 225

    assert skills["failed_postings"] == 25

    assert len(skills["errors"]) >= 1

    for skill in skills["top_skills"]:

        assert skill["count"] == 225

        assert skill["percentage"] == 100.0

    print(
        "\nTEST 4 PASSED: "
        "Failed batch handled gracefully."
    )


# ==========================================
# TEST 5: UNEVEN BATCH SIZES
# ==========================================

with patch(
    "parallel_analysis.analyze_skills",
    side_effect=mock_analyze_skills
):

    result = run_analysis(
        graph,
        count=237
    )

    skills = result[
        "analysis"
    ]["skills_analysis"]

    assert skills["total_batches"] == 10

    assert skills["analyzed_postings"] == 237

    for skill in skills["top_skills"]:

        assert skill["count"] == 237

    print(
        "\nTEST 5 PASSED: "
        "Uneven batch sizes handled correctly."
    )


# ==========================================
# TEST 6: THRESHOLD BOUNDARY
# ==========================================

with (
    patch(
        "agent.analyze_skills",
        side_effect=mock_analyze_skills
    ),

    patch(
        "parallel_analysis.analyze_skills",
        side_effect=mock_analyze_skills
    )
):

    result_200 = run_analysis(
        graph,
        count=200
    )

    result_201 = run_analysis(
        graph,
        count=201
    )

    assert (
        result_200["analysis_mode"]
        == "sequential"
    )

    assert (
        result_201["analysis_mode"]
        == "parallel_send"
    )

    assert (
        result_201["analysis"]["skills_analysis"]
        ["total_batches"] == 9
    )

    print(
        "\nTEST 6 PASSED: "
        "Parallel threshold respected."
    )


print(
    "\nALL PARALLEL ANALYSIS TESTS PASSED."
)