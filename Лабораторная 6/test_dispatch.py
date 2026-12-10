"""Тесты без pytest: 11 assert-кейсов и счётчик.
Запуск: python test_dispatch.py
"""

import json
import os
import tempfile

import models
from models import make_shipment, add_reference, PRODUCTS
from storage import Registry
from search import multi, by_product, by_status, by_destination
from sorting import sort_by_keys, binary_search
from report import summary, export_summary


results = []


def raises(exception_type, function):
    """Проверяет, что function поднимает ожидаемый тип исключения."""
    try:
        function()
    except exception_type:
        return
    except Exception as other:
        raise AssertionError(
            f"ожидался {exception_type.__name__}, получен "
            f"{type(other).__name__}: {other}"
        ) from other
    raise AssertionError(f"{exception_type.__name__} не поднят")


def check(name, function):
    try:
        function()
        results.append((name, True, ""))
    except AssertionError as exc:
        results.append((name, False, f"assert: {exc}"))
    except Exception as exc:
        results.append((name, False, f"{type(exc).__name__}: {exc}"))


def run_tests():
    # Изолируем тесты: исходные dicts.json и shipments.json проекта не меняются.
    old_dict_path = models.DICT_PATH
    old_dicts = {name: set(values) for name, values in models.DICTS.items()}

    with tempfile.TemporaryDirectory(prefix="lr6_tests_") as tmp:
        models.DICT_PATH = os.path.join(tmp, "dicts.json")
        # Меняем содержимое существующих множеств, не заменяя их: PRODUCTS,
        # STATUSES и TRANSPORT остаются ссылками на те же объекты.
        for name, values in old_dicts.items():
            models.DICTS[name].clear()
            models.DICTS[name].update(values)
        # t04 должен проверить именно первое добавление, даже если значение
        # уже присутствует в основном справочнике проекта.
        models.PRODUCTS.discard("Керосин ТС-1")
        models._save_dicts()

        test_json = os.path.join(tmp, "shipments_test.json")
        reg = Registry(test_json)
        demo = [
            ("2026-10-05", "АИ-92", 2400, "НПЗ Омск", "жд", "доставлено"),
            ("2026-11-02", "ДТ", 5100, "Станция Войновка", "жд", "в пути"),
            ("2026-11-18", "АИ-95", 1800, "НПЗ Омск", "авто", "погрузка"),
            ("2026-11-20", "мазут М-100", 7300, "Порт Приморск", "вода", "план"),
            ("2026-11-25", "СУГ", 900, "ГНС Челябинск", "авто", "план"),
        ]
        for date, product, volume, destination, transport, status in demo:
            reg.add(make_shipment(reg.next_id(), date, product, volume,
                                  destination, transport, status))

        def t01_multi_empty():
            ids = multi(reg)
            assert ids == set()
            assert isinstance(ids, set)

        def t02_multi_one_criterion():
            ids = multi(reg, status="в пути")
            assert ids == by_status(reg, "в пути") == {2}
            assert multi(reg, status="в пути", date_from=None, date_to=None) == ids

        def t03_copy_not_link():
            ids = by_product(reg, "АИ-92")
            ids.add(999)
            assert 999 not in reg.by_product["АИ-92"]
            assert reg.by_product["АИ-92"] == {1}

        def t04_add_reference_twice():
            assert add_reference("products", "Керосин ТС-1") is True
            assert "Керосин ТС-1" in PRODUCTS
            assert add_reference("products", "Керосин ТС-1") is False
            raises(KeyError, lambda: add_reference("no_such", "x"))

        def t05_shipment_after_refill():
            rec = make_shipment(
                reg.next_id(), "2026-11-30", "Керосин ТС-1", 1200,
                "НПЗ Омск", "жд", "план"
            )
            assert rec["product"] == "Керосин ТС-1"
            raises(ValueError, lambda: make_shipment(
                99, "2026-11-30", "Керосин ТС-2", 100,
                "НПЗ Омск", "жд", "план"
            ))
            reg.add(rec)  # id=6

        def t06_destination_substring():
            assert by_destination(reg, "Омск") == {1, 3, 6}
            assert by_destination(reg, "Войновка") == {2}
            assert by_destination(reg, "zzz") == set()
            assert by_destination(reg, "   ") == set()

        def t08_volume_bounds():
            raises(ValueError, lambda: make_shipment(
                99, "2026-11-30", "АИ-92", 0, "НПЗ Омск", "жд", "план"
            ))
            raises(ValueError, lambda: make_shipment(
                99, "2026-11-30", "АИ-92", 100001, "НПЗ Омск", "жд", "план"
            ))
            rec = make_shipment(
                99, "2026-11-30", "АИ-92", 100000,
                "НПЗ Омск", "жд", "план"
            )
            assert rec["volume"] == 100000

        def t09_summary_full():
            ids = reg.all_ids()
            result = summary(reg, ids)
            assert sum(result["volume_by_product"].values()) == 18700
            assert sum(result["volume_by_status"].values()) == 18700
            assert result["unique_destinations"] == 4
            assert result["shipments"] == 6

            summary_path = os.path.join(tmp, "summary_test.json")
            assert export_summary(reg, ids, summary_path) is True
            with open(summary_path, encoding="utf-8") as fh:
                assert json.load(fh) == result

            empty = Registry(os.path.join(tmp, "shipments_empty_test.json"))
            empty_path = os.path.join(tmp, "summary_empty.json")
            assert export_summary(empty, set(), empty_path) is False
            assert not os.path.exists(empty_path)

        def t10_persistence():
            reg.save()
            reg2 = Registry(test_json)
            assert reg2.records == reg.records
            assert reg2.by_product["Керосин ТС-1"] == {6}
            assert reg2.by_product["АИ-92"] == {1}

        def t07_delete_last_id():
            assert reg.delete(6) is True
            assert "Керосин ТС-1" not in reg.by_product
            assert by_product(reg, "Керосин ТС-1") == set()
            assert reg.by_product["АИ-92"] == {1}

        def t11_new_ops():
            # Равные значения первого ключа упорядочиваются по id.
            assert sort_by_keys(reg, {4, 5}, "status") == [4, 5]

            assert reg.edit(5, status="погрузка") is True
            assert 5 not in reg.by_status.get("план", set())
            assert 5 in reg.by_status["погрузка"]
            assert reg.records[5]["status"] == "погрузка"
            current = summary(reg, reg.all_ids())
            assert current["volume_by_status"]["погрузка"] == 2700

            ok, reason = reg.remove_reference("statuses", "доставлено")
            assert ok is False and "by_status" in reason

            assert add_reference("products", "Тест-маркер") is True
            ok, reason = reg.remove_reference("products", "Тест-маркер")
            assert ok is True
            assert "Тест-маркер" not in PRODUCTS

            sorted_ids = sort_by_keys(reg, reg.all_ids(), "date")
            assert binary_search(
                reg, sorted_ids, "date", "2026-11-20"
            ) == 4
            assert binary_search(
                reg, sorted_ids, "date", "2026-12-31"
            ) is None

        # Сводка и round-trip идут до удаления id=6, как требует методичка.
        for function in (
            t01_multi_empty,
            t02_multi_one_criterion,
            t03_copy_not_link,
            t04_add_reference_twice,
            t05_shipment_after_refill,
            t06_destination_substring,
            t08_volume_bounds,
            t09_summary_full,
            t10_persistence,
            t07_delete_last_id,
            t11_new_ops,
        ):
            check(function.__name__, function)

    # Возвращаем глобальные справочники проекта без изменения пользовательского файла.
    for name, values in old_dicts.items():
        models.DICTS[name].clear()
        models.DICTS[name].update(values)
    models.DICT_PATH = old_dict_path


if __name__ == "__main__":
    run_tests()
    passed = sum(1 for _, ok, _ in results if ok)
    for name, ok, reason in results:
        print(f"ok {name}" if ok else f"FAIL {name} — {reason}")
    print(f"пройдено {passed} из {len(results)}")
    if passed != 11:
        raise SystemExit(1)
