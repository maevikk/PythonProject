"""Реестр отгрузок: словарь записей + словари-индексы."""
import json
import os

from models import DICTS, make_shipment, remove_reference as remove_reference_value


class Registry:
    def __init__(self, path="shipments.json"):
        self.path = path
        self.records = {}
        self.by_product = {}
        self.by_destination = {}
        self.by_status = {}
        self.load()

    def _index_add(self, rec):
        for index, field in ((self.by_product, "product"),
                             (self.by_destination, "destination"),
                             (self.by_status, "status")):
            index.setdefault(rec[field], set()).add(rec["id"])

    def _index_remove(self, rec):
        for index, field in ((self.by_product, "product"),
                             (self.by_destination, "destination"),
                             (self.by_status, "status")):
            ids = index.get(rec[field])
            if ids is not None:
                ids.discard(rec["id"])
                if not ids:
                    del index[rec[field]]

    def _rebuild_indexes(self):
        self.by_product.clear()
        self.by_destination.clear()
        self.by_status.clear()
        for rec in self.records.values():
            self._index_add(rec)

    def load(self):
        if not os.path.exists(self.path):
            return
        with open(self.path, encoding="utf-8") as fh:
            raw = json.load(fh)
        self.records = {int(key): value for key, value in raw.items()}
        self._rebuild_indexes()

    def save(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self.records, fh, ensure_ascii=False, indent=2)

    def next_id(self):
        return max(self.records, default=0) + 1

    def add(self, rec):
        self.records[rec["id"]] = rec
        self._index_add(rec)
        self.save()

    def delete(self, shipment_id):
        rec = self.records.pop(shipment_id, None)
        if rec is not None:
            self._index_remove(rec)
            self.save()
        return rec is not None

    def get(self, shipment_id):
        return self.records.get(shipment_id)

    def all_ids(self):
        return set(self.records)

    def remove_reference(self, name, value):
        """Удаляет значение справочника, только если на него нет ссылок."""
        if name not in DICTS:
            raise KeyError(f"нет такого справочника: {name!r}")

        used = []
        if name == "products":
            ids = self.by_product.get(value, set())
            if ids:
                used.append(f"by_product: {len(ids)} записей")
        elif name == "statuses":
            ids = self.by_status.get(value, set())
            if ids:
                used.append(f"by_status: {len(ids)} записей")
        elif name == "transports":
            count = sum(1 for rec in self.records.values()
                        if rec["transport"] == value)
            if count:
                used.append(f"records: {count} записей (индекса нет)")

        if used:
            return False, "значение используется — " + "; ".join(used)

        removed = remove_reference_value(name, value)
        if removed:
            return True, ""
        return False, "значения нет в справочнике"

    def edit(self, shipment_id, **fields):
        """Снимает старые ссылки, обновляет запись, добавляет новые и сохраняет."""
        rec = self.records.get(shipment_id)
        if rec is None:
            return False
        if not fields:
            return True

        allowed = {"date", "product", "volume", "destination", "transport", "status"}
        unknown = set(fields) - allowed
        if unknown:
            raise ValueError(f"неизвестные поля: {sorted(unknown)}")

        updated = dict(rec)
        updated.update(fields)
        # Проверяем новые данные до изменения записи и индексов.
        checked = make_shipment(
            shipment_id, updated["date"], updated["product"], updated["volume"],
            updated["destination"], updated["transport"], updated["status"]
        )

        self._index_remove(rec)
        for key, value in checked.items():
            if key != "id":
                rec[key] = value
        self._index_add(rec)
        self.save()
        return True
