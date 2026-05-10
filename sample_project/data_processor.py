"""
Data-processing utilities.
Contains intentional bugs for demo/testing purposes.
"""
from typing import Any, Dict, List, Optional


def flatten_list(nested: list) -> list:
    """Recursively flatten an arbitrarily nested list."""
    result = []
    for item in nested:
        if isinstance(item, list):
            result.extend(flatten_list(item))
        else:
            result.append(item)
    return result


def remove_duplicates(items: list) -> list:
    """Return items with duplicates removed (order preserved).

    BUG: appends the item *before* checking whether it is already seen,
    so every element ends up in result regardless.
    """
    seen = []
    result = []
    for item in items:
        result.append(item)        # BUG: should be inside the `if` below
        if item not in seen:
            seen.append(item)
    return result                  # returns all items, duplicates included


def group_by(items: List[Dict], key: str) -> Dict[str, List]:
    """Group a list of dicts by the value of `key`.

    BUG: raises KeyError if any dict is missing `key`.
    """
    groups: Dict[str, List] = {}
    for item in items:
        group_key = item[key]      # BUG: should use item.get(key)
        groups.setdefault(group_key, []).append(item)
    return groups


def calculate_stats(numbers: List[float]) -> Dict[str, float]:
    """Return basic descriptive statistics for a list of numbers.

    BUG: median calculation is wrong for even-length lists —
    picks the upper-middle element instead of averaging both midpoints.
    """
    if not numbers:
        return {}

    total = sum(numbers)
    count = len(numbers)
    mean  = total / count

    sorted_nums = sorted(numbers)
    mid    = count // 2
    median = sorted_nums[mid]      # BUG: off-by-one for even-length lists

    variance = sum((x - mean) ** 2 for x in numbers) / count
    std_dev  = variance ** 0.5

    return {
        "mean":    mean,
        "median":  median,
        "std_dev": std_dev,
        "min":     min(numbers),
        "max":     max(numbers),
        "count":   count,
    }


def merge_dicts(*dicts: Optional[dict]) -> dict:
    """Merge dicts left-to-right; later values win.

    BUG: does not guard against None inputs — update(None) raises TypeError.
    """
    result: dict = {}
    for d in dicts:
        result.update(d)           # BUG: will raise TypeError if d is None
    return result


def paginate(items: list, page: int, page_size: int) -> Dict[str, Any]:
    """Return a page of items.

    BUG: no validation for page <= 0 or page_size <= 0,
    leading to negative slice indices and nonsensical results.
    """
    start = (page - 1) * page_size   # BUG: negative when page <= 0
    end   = start + page_size

    total_pages = (len(items) + page_size - 1) // page_size if page_size else 0

    return {
        "items":       items[start:end],
        "page":        page,
        "page_size":   page_size,
        "total":       len(items),
        "total_pages": total_pages,
    }
