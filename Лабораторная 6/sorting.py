"""Сортировка множества id и бинарный поиск по точному значению."""

KEYS = {"id", "date", "product", "volume", "destination", "transport", "status"}


def sort_ids(reg, ids, key="date", reverse=False):
    if key not in KEYS:
        raise ValueError(f"неизвестный ключ сортировки: {key!r}")
    return sorted(ids, key=lambda sid: reg.records[sid][key], reverse=reverse)


def sort_by_keys(reg, ids, *keys, reverse=False):
    """Сортировка по полям; id автоматически служит тай-брейком."""
    for key in keys:
        if key not in KEYS:
            raise ValueError(f"неизвестный ключ сортировки: {key!r}")
    sort_keys = list(keys)
    if "id" not in sort_keys:
        sort_keys.append("id")
    return sorted(
        ids,
        key=lambda sid: tuple(reg.records[sid][key] for key in sort_keys),
        reverse=reverse,
    )


def binary_search(reg, sorted_ids, key, target):
    """Ищет точное значение за O(log n) в id, заранее отсортированных по key."""
    if key not in KEYS:
        raise ValueError(f"неизвестный ключ сортировки: {key!r}")

    lo, hi = 0, len(sorted_ids) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        mid_value = reg.records[sorted_ids[mid]][key]
        if mid_value == target:
            return sorted_ids[mid]
        if mid_value < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return None
