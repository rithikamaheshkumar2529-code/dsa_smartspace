"""Bubble sort and insertion sort, written by hand (CLO3).

Neither uses sorted() / list.sort().  Both return a NEW list (the input is
copied first, which costs O(n) extra space; the sorting itself is in place).
Both are stable: equal keys keep their original order.
"""
from collections import namedtuple

SortResult = namedtuple("SortResult", ["items", "comparisons", "operations"])
# operations = swaps for bubble sort, element shifts for insertion sort


def bubble_sort(items, key_fn=lambda x: x, reverse=False):
    """Repeatedly swap adjacent out-of-order pairs; the largest value
    'bubbles' to the end each pass.  Worst O(n^2); best O(n) because we stop
    when a full pass makes no swap."""
    arr = list(items)
    comparisons = swaps = 0
    n = len(arr)
    for i in range(n - 1):
        swapped = False
        for j in range(n - 1 - i):
            comparisons += 1
            a, b = key_fn(arr[j]), key_fn(arr[j + 1])
            out_of_order = (a < b) if reverse else (a > b)
            if out_of_order:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swaps += 1
                swapped = True
        if not swapped:
            break
    return SortResult(arr, comparisons, swaps)


def insertion_sort(items, key_fn=lambda x: x, reverse=False):
    """Grow a sorted prefix: take the next item and slide it left into place.
    Worst O(n^2); best O(n) (already sorted); very good on small or nearly
    sorted data, which is why it ranks the few recommendation results."""
    arr = list(items)
    comparisons = shifts = 0
    for i in range(1, len(arr)):
        current = arr[i]
        current_key = key_fn(current)
        j = i - 1
        while j >= 0:
            comparisons += 1
            other = key_fn(arr[j])
            must_move = (other < current_key) if reverse else (other > current_key)
            if not must_move:
                break
            arr[j + 1] = arr[j]
            shifts += 1
            j -= 1
        arr[j + 1] = current
    return SortResult(arr, comparisons, shifts)
