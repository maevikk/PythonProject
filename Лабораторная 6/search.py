"""Поиск: точные индексы и проход по records для поиска подстроки."""


def _intersect(sets):
    result = None
    for current in sets:
        result = current if result is None else result & current
    return result if result is not None else set()


def by_product(reg, value):
    return set(reg.by_product.get(value, ()))


def by_destination_exact(reg, value):
    """Точное совпадение пункта назначения по индексу O(1)."""
    return set(reg.by_destination.get(value, ()))


def by_destination(reg, value):
    """Поиск подстроки проходом по records: O(n) на запрос."""
    needle = value.strip()
    if not needle:
        return set()
    return {
        sid for sid, rec in reg.records.items()
        if needle in rec["destination"]
    }


def by_destination_substring(reg, value):
    """Совместимое имя для прежней версии проекта."""
    return by_destination(reg, value)


def by_status(reg, value):
    return set(reg.by_status.get(value, ()))


def by_date_range(reg, date_from, date_to):
    return {
        sid for sid, rec in reg.records.items()
        if date_from <= rec["date"] <= date_to
    }


def by_volume_range(reg, lo, hi):
    return {
        sid for sid, rec in reg.records.items()
        if lo <= rec["volume"] <= hi
    }


def multi(reg, *, product=None, destination=None, status=None,
          date_from=None, date_to=None, volume_lo=None, volume_hi=None):
    """Составной поиск: каждый непустой критерий даёт множество; итог — пересечение."""
    sets = []
    if product:
        sets.append(by_product(reg, product))
    if destination:
        sets.append(by_destination(reg, destination))
    if status:
        sets.append(by_status(reg, status))
    if date_from is not None or date_to is not None:
        sets.append(by_date_range(reg, date_from or "", date_to or "9999-12-31"))
    if volume_lo is not None or volume_hi is not None:
        sets.append(by_volume_range(reg, volume_lo or 0, volume_hi or 1e18))
    return _intersect(sets)
