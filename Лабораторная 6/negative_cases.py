"""Наглядный запуск трёх отрицательных сценариев из части 2 методички.

По методичке кейсы демонстрируются вручную на временном реестре;
основные shipments.json и dicts.json не изменяются.
Запуск: python negative_cases.py
"""

import builtins
import os
import tempfile

import models
from main import cmd_search, cmd_summary, seed
from models import make_shipment, STATUSES
from storage import Registry
from search import by_status
from sorting import sort_by_keys


def run_menu_search(reg, answers):
    original_input = builtins.input
    iterator = iter(answers)
    builtins.input = lambda _prompt="": next(iterator)
    try:
        cmd_search(reg)
    finally:
        builtins.input = original_input


def case_a_empty_product_index():
    print("\n" + "=" * 68)
    print("КЕЙС А. Пустое множество в by_product до добавления отгрузок")
    print("=" * 68)

    with tempfile.TemporaryDirectory() as tmp:
        reg = Registry(os.path.join(tmp, "shipments.json"))
        seed(reg)  # В демо-реестре нет отгрузки «Керосин ТС-1».
        product = "Керосин ТС-1"

        # Живое значение справочника при отсутствии носителей в records.
        models.PRODUCTS.add(product)
        reg.by_product[product] = set()

        print("Значение есть в PRODUCTS:", product in models.PRODUCTS)
        print("Носителей продукта в records:",
              sum(1 for rec in reg.records.values() if rec["product"] == product))
        print("Индекс by_product:", reg.by_product[product])

        print("\nМеню 4 — поиск по продукту «Керосин ТС-1»:")
        run_menu_search(reg, [product, "", "", "", "", "", ""])

        print("\nМеню 6 — сводка:")
        cmd_summary(reg)
        print("Керосин ТС-1: 0 т — в records нет отгрузок этого продукта.")

        print("Сломанный слой: индекс by_product содержит пустое множество.")
        print("Минимальный фикс: не трогать индексы вручную; при необходимости "
              "перестроить их через reg._rebuild_indexes().")


def case_b_remove_cancelled_status():
    print("\n" + "=" * 68)
    print("КЕЙС Б. Удаление «отменено» из STATUSES при существующей записи")
    print("=" * 68)

    with tempfile.TemporaryDirectory() as tmp:
        reg = Registry(os.path.join(tmp, "shipments.json"))
        rec = make_shipment(
            reg.next_id(), "2026-11-30", "АИ-92", 500,
            "НПЗ Омск", "жд", "отменено"
        )
        reg.add(rec)

        print("Старая запись создана, ID:", rec["id"])
        print("До удаления статуса:", sorted(by_status(reg, "отменено")))

        STATUSES.discard("отменено")
        try:
            print("После удаления статуса старая запись находится:",
                  sorted(by_status(reg, "отменено")))
            try:
                make_shipment(
                    reg.next_id(), "2026-12-01", "АИ-92", 600,
                    "НПЗ Омск", "жд", "отменено"
                )
            except ValueError as exc:
                print("Создание новой записи отклонено:", exc)
            else:
                print("ОШИБКА: новая запись неожиданно принята")
        finally:
            STATUSES.add("отменено")

        print("Сломанный слой: справочник допустимых значений.")
        print("Минимальный фикс: вернуть значение через add_reference(" 
              "'statuses', 'отменено'); существующие записи не менять.")


def case_c_bad_sort_key():
    print("\n" + "=" * 68)
    print("КЕЙС В. Ключ сортировки с пробелом")
    print("=" * 68)

    with tempfile.TemporaryDirectory() as tmp:
        reg = Registry(os.path.join(tmp, "shipments.json"))
        seed(reg)
        snapshot = dict(reg.records)
        try:
            sort_by_keys(reg, reg.all_ids(), "product ")
        except ValueError as exc:
            print("Ошибка до начала сортировки:", exc)
        else:
            print("ОШИБКА: некорректный ключ неожиданно принят")
        print("Реестр после ошибки не изменился:", reg.records == snapshot)

    print("Сломанный слой: контракт функции сортировки — недопустимый ключ.")
    print("Минимальный фикс: исправить имя ключа; ранний отказ оставляем.")


def main():
    case_a_empty_product_index()
    case_b_remove_cancelled_status()
    case_c_bad_sort_key()


if __name__ == "__main__":
    main()
