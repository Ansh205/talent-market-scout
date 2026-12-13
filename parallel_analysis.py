import os
import math

from collections import Counter, defaultdict
from typing import TypedDict

from langgraph.types import Send

from market_analysis import analyze_skills


# ==========================================
# CONFIGURATION
# ==========================================

BATCH_SIZE = 25

PARALLEL_THRESHOLD = 200

MAX_CONCURRENCY = max(
    1,
    min(
        10,
        int(os.getenv("MAX_CONCURRENCY", "3"))
    )
)


# ==========================================
# WORKER STATE
# ==========================================

class SkillWorkerState(TypedDict):

    batch_id: int

    batch_jobs: list[dict]


# ==========================================
# DYNAMIC BATCH DISPATCH
# ==========================================

def dispatch_skill_batches(state):

    jobs = state.get("postings") or []

    total = len(jobs)

    # Small datasets use existing sequential logic.
    if total <= PARALLEL_THRESHOLD:

        print(
            f"[Analysis] Sequential mode: "
            f"{total} postings"
        )

        return "sequential_skills"

    # Large datasets use LangGraph Send.
    total_batches = math.ceil(
        total / BATCH_SIZE
    )

    print(
        f"\n[Send API] Dispatching "
        f"{total_batches} batches "
        f"for {total} postings"
    )

    tasks = []

    for start in range(
        0,
        total,
        BATCH_SIZE
    ):

        batch_id = start // BATCH_SIZE + 1

        batch = jobs[
            start:start + BATCH_SIZE
        ]

        tasks.append(
            Send(
                "skill_worker",
                {
                    "batch_id": batch_id,
                    "batch_jobs": batch
                }
            )
        )

    return tasks


# ==========================================
# FAILED BATCH RESULT
# ==========================================

def failed_batch_result(
    batch_id,
    total,
    error
):

    return {

        "batch_id": batch_id,

        "total_postings": total,

        "analyzed_postings": 0,

        "failed_postings": total,

        "postings_with_skills": 0,

        "empty_skill_postings": 0,

        "top_skills": [],

        "errors": [
            f"Batch {batch_id} failed: {error}"
        ]
    }


# ==========================================
# PROCESS ONE BATCH
# ==========================================

def process_skill_batch(
    llm,
    batch_id,
    jobs
):

    print(
        f"[Worker {batch_id}] "
        f"Started: {len(jobs)} postings"
    )

    try:

        result = analyze_skills(
            llm=llm,
            jobs=jobs,
            batch_size=BATCH_SIZE,

            # Preserve every skill for
            # global aggregation.
            top_n=None
        )

        result["batch_id"] = batch_id

        result["errors"] = [
            f"Worker {batch_id}: {error}"
            for error in result.get("errors", [])
        ]

        print(
            f"[Worker {batch_id}] "
            f"Completed: "
            f"{result['analyzed_postings']}"
            f"/{len(jobs)} postings"
        )

        return result

    except Exception as exc:

        print(
            f"[Worker {batch_id}] "
            f"Failed: {type(exc).__name__}"
        )

        return failed_batch_result(
            batch_id=batch_id,
            total=len(jobs),
            error=type(exc).__name__
        )


# ==========================================
# MERGE ALL PARALLEL RESULTS
# ==========================================

def merge_skill_batches(
    batch_results,
    total_postings
):

    skill_counts = Counter()

    skill_evidence = defaultdict(list)

    errors = []

    analyzed_postings = 0

    postings_with_skills = 0

    empty_skill_postings = 0

    successful_batches = 0

    partial_batches = 0

    failed_batches = 0

    expected_batches = math.ceil(
        total_postings / BATCH_SIZE
    )

    seen_batches = set()

    # Stable ordering makes aggregation
    # independent of worker completion order.
    ordered_results = sorted(
        batch_results,
        key=lambda item: item["batch_id"]
    )

    for result in ordered_results:

        batch_id = result["batch_id"]

        if batch_id in seen_batches:

            errors.append(
                f"Duplicate batch result "
                f"{batch_id} ignored."
            )

            continue

        if not 1 <= batch_id <= expected_batches:

            errors.append(
                f"Unexpected batch ID "
                f"{batch_id} ignored."
            )

            continue

        seen_batches.add(batch_id)

        batch_total = result.get(
            "total_postings", 0
        )

        batch_analyzed = result.get(
            "analyzed_postings", 0
        )

        analyzed_postings += batch_analyzed

        postings_with_skills += result.get(
            "postings_with_skills", 0
        )

        empty_skill_postings += result.get(
            "empty_skill_postings", 0
        )

        errors.extend(
            result.get("errors", [])
        )

        # Classify batch processing status.
        if batch_analyzed == 0:

            failed_batches += 1

        elif batch_analyzed < batch_total:

            partial_batches += 1

        else:

            successful_batches += 1

        # Merge counts and source evidence.
        for item in result.get(
            "top_skills", []
        ):

            skill = item["skill"]

            skill_counts[skill] += item["count"]

            skill_evidence[skill].extend(
                item.get("evidence", [])
            )

    # Account for any missing batch results.
    missing_batches = (
        set(range(1, expected_batches + 1))
        - seen_batches
    )

    for batch_id in sorted(missing_batches):

        failed_batches += 1

        errors.append(
            f"Missing result for batch {batch_id}."
        )

    # Rank globally, not separately per batch.
    ranked_skills = sorted(
        skill_counts.items(),
        key=lambda item: (
            -item[1],
            item[0].casefold(),
            item[0]
        )
    )

    top_skills = []

    for skill, count in ranked_skills[:20]:

        percentage = (
            round(
                count / analyzed_postings * 100,
                2
            )
            if analyzed_postings
            else 0
        )

        top_skills.append({

            "skill": skill,

            "count": count,

            "percentage": percentage,

            "evidence": skill_evidence[skill]
        })

    skill_coverage = (
        round(
            postings_with_skills
            / analyzed_postings,
            4
        )
        if analyzed_postings
        else 0.0
    )

    print(
        f"\n[Aggregation] "
        f"Successful batches: {successful_batches}"
    )

    print(
        f"[Aggregation] "
        f"Partial batches: {partial_batches}"
    )

    print(
        f"[Aggregation] "
        f"Failed batches: {failed_batches}"
    )

    print(
        f"[Aggregation] "
        f"Analyzed postings: "
        f"{analyzed_postings}/{total_postings}"
    )

    return {

        "total_postings": total_postings,

        "analyzed_postings": analyzed_postings,

        "failed_postings": (
            total_postings - analyzed_postings
        ),

        "batch_size": BATCH_SIZE,

        "top_skills": top_skills,

        "errors": errors,

        "postings_with_skills": (
            postings_with_skills
        ),

        "empty_skill_postings": (
            empty_skill_postings
        ),

        "skill_coverage": skill_coverage,

        "source_description_type": "snippet",

        "processing_mode": "parallel_send",

        "total_batches": expected_batches,

        "successful_batches": successful_batches,

        "partial_batches": partial_batches,

        "failed_batches": failed_batches,

        "limitations": [

            "Adzuna provides partial job descriptions.",

            "Skill frequencies reflect mentions "
            "in available snippets.",

            "Absence of a skill does not mean "
            "it is not required.",

            "Skill frequencies may underestimate "
            "actual market demand.",

            "Failed or incomplete batches may "
            "reduce analytical coverage."
        ]
    }