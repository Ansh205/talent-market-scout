from datetime import datetime, timezone

from langgraph.store.memory import InMemoryStore
from langgraph.store.base import BaseStore


# Shared memory across graph threads.
memory_store = InMemoryStore()


# ==========================================
# MEMORY NAMESPACE
# ==========================================

def get_namespace(user_id):

    if not user_id:
        raise ValueError("User ID is required.")

    return (
        "talent_market_scout",
        str(user_id),
        "preferences"
    )


# ==========================================
# RETRIEVE MEMORY
# ==========================================

def get_user_memory(
    user_id,
    store: BaseStore = memory_store
):

    namespace = get_namespace(user_id)

    item = store.get(
        namespace,
        "recruiter_profile"
    )

    if item is None:
        return {}

    return dict(item.value)


# ==========================================
# SAVE MEMORY
# ==========================================

def save_user_memory(
    user_id,
    state,
    thread_id,
    store: BaseStore = memory_store
):

    namespace = get_namespace(user_id)

    previous = get_user_memory(
        user_id,
        store
    )

    completed_threads = list(
        previous.get("completed_threads", [])
    )

    # Prevent duplicate counting if a node
    # is executed again for the same thread.
    if thread_id in completed_threads:
        return previous

    completed_threads.append(thread_id)

    profile = {

        "preferred_location": (
            state.get("location") or ""
        ),

        "preferred_seniority": (
            state.get("seniority") or ""
        ),

        "preferred_work_mode": (
            state.get("work_mode") or "Any"
        ),

        "preferred_currency": (
            state.get("currency") or ""
        ),

        "last_role": (
            state.get("role") or ""
        ),

        "completed_requests": (
            previous.get("completed_requests", 0)
            + 1
        ),

        "completed_threads": completed_threads,

        "updated_at": datetime.now(
            timezone.utc
        ).isoformat()
    }

    store.put(
        namespace,
        "recruiter_profile",
        profile
    )

    return profile


# ==========================================
# APPLY REMEMBERED PREFERENCES
# ==========================================

def apply_memory(state, profile):

    updated_fields = {}

    field_mapping = {

        "location": "preferred_location",

        "seniority": "preferred_seniority",

        "work_mode": "preferred_work_mode",

        "currency": "preferred_currency"
    }

    for field, memory_field in (
        field_mapping.items()
    ):

        current_value = state.get(field)

        remembered_value = profile.get(
            memory_field
        )

        # Only missing values are filled.
        # Explicit "Any" and "Auto" choices
        # must not be overwritten.
        if (
            current_value is None
            or current_value == ""
        ) and remembered_value:

            updated_fields[field] = (
                remembered_value
            )

    return updated_fields


# ==========================================
# DELETE MEMORY
# ==========================================

def clear_user_memory(
    user_id,
    store: BaseStore = memory_store
):

    namespace = get_namespace(user_id)

    store.delete(
        namespace,
        "recruiter_profile"
    )