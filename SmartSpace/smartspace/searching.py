"""Linear and binary search with comparison counters (CLO3).

Both take a key function so the same code searches by ID, name or location.
The counters are produced by these loops themselves, so the numbers shown in
the app are genuine.
"""
from collections import namedtuple

SearchResult = namedtuple("SearchResult", ["matches", "comparisons"])


def linear_search(items, key_fn, target, mode="exact", find_all=True):
    """Check every item in turn.  Best O(1), worst O(n), extra space O(1).
    No ordering needed.  mode='contains' allows partial text matches."""
    wanted = str(target).strip().lower()
    matches, comparisons = [], 0
    for item in items:
        comparisons += 1
        value = str(key_fn(item)).lower()
        hit = (wanted == value) if mode == "exact" else (wanted in value)
        if hit:
            matches.append(item)
            if not find_all:
                break
    return SearchResult(matches, comparisons)


def binary_search(sorted_items, key_fn, target):
    """Halve the search range each step.  Best O(1), worst O(log n), space O(1).

    PRECONDITION: sorted_items must be sorted ascending by key_fn, and
    `target` must be the same type as key_fn's result (we use the NUMERIC
    property key, so SR99 < SR101 as it should).
    One loop pass = one comparison (a three-way compare).
    """
    low, high, comparisons = 0, len(sorted_items) - 1, 0
    while low <= high:
        mid = (low + high) // 2
        comparisons += 1
        value = key_fn(sorted_items[mid])
        if value == target:
            return SearchResult([sorted_items[mid]], comparisons)
        if value < target:
            low = mid + 1
        else:
            high = mid - 1
    return SearchResult([], comparisons)


def is_sorted(items, key_fn):
    """O(n) check used to protect binary search from unsorted input."""
    for i in range(1, len(items)):
        if key_fn(items[i - 1]) > key_fn(items[i]):
            return False
    return True
