"""Реестр (таблица), сводка по отгрузкам и экспорт сводки."""
from collections import defaultdict
import json
import os


def table(reg, ids, widths=(6, 12, 22, 10, 26, 9, 12)):
    head = ["ID", "Дата", "Продукт", "т", "Пункт назначения", "Трансп.", "Статус"]
    lines = [" | ".join(h.ljust(w) for h, w in zip(head, widths))]
    for sid in ids:
        rec = reg.records[sid]
        row = [str(rec[field]) for field in
               ("id", "date", "product", "volume", "destination", "transport", "status")]
        lines.append(" | ".join(value.ljust(width)[:width]
                                 for value, width in zip(row, widths)))
    return "\n".join(lines)


def summary(reg, ids):
    """Группирует выбранные записи непосредственно из records (листинг 5)."""
    by_product = defaultdict(float)
    by_status = defaultdict(float)
    destinations = set()
    for sid in ids:
        rec = reg.records[sid]
        by_product[rec["product"]] += rec["volume"]
        by_status[rec["status"]] += rec["volume"]
        destinations.add(rec["destination"])
    return {
        "volume_by_product": dict(by_product),
        "volume_by_status": dict(by_status),
        "unique_destinations": len(destinations),
        "shipments": len(ids),
    }


def export_summary(reg, ids, path=None):
    """Экспортирует summary.json; пустой реестр не создаёт файл."""
    if not ids:
        return False
    if path is None:
        path = os.path.join(os.path.dirname(reg.path) or ".", "summary.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(summary(reg, ids), fh, ensure_ascii=False, indent=2)
    return True
