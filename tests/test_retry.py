from agent import route_after_fetch

cases = [
    (50, 0, "analyse_market"),
    (10, 0, "broaden_search"),
    (20, 1, "broaden_search"),
    (5, 2, "analyse_market"),
    (0, 2, "analyse_market")
]

for count, retries, expected in cases:

    state = {
        "postings": [{} for _ in range(count)],
        "retry_count": retries,
        "min_postings": 30
    }

    actual = route_after_fetch(state)

    assert actual == expected

    print(
        f"Postings={count}, "
        f"Retries={retries}, "
        f"Next={actual} - PASS"
    )

print("\nAll retry tests passed!")