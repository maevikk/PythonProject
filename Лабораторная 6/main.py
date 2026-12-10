"""Консольное меню диспетчерской отгрузок."""
import argparse

from models import (
    DICTS,
    PRODUCTS,
    STATUSES,
    TRANSPORT,
    add_reference,
    make_shipment,
)
from storage import Registry
from search import multi
from sorting import sort_by_keys
from report import table, summary, export_summary


def seed(reg):
    """Заполняет пустой реестр демонстрационными пятью записями."""
    demo = [
        ("2026-10-05", "АИ-92", 2400, "НПЗ Омск", "жд", "доставлено"),
        ("2026-11-02", "ДТ", 5100, "Станция Войновка", "жд", "в пути"),
        ("2026-11-18", "АИ-95", 1800, "НПЗ Омск", "авто", "погрузка"),
        ("2026-11-20", "мазут М-100", 7300, "Порт Приморск", "вода", "план"),
        ("2026-11-25", "СУГ", 900, "ГНС Челябинск", "авто", "план"),
    ]
    for date, product, volume, destination, transport, status in demo:
        rec = make_shipment(reg.next_id(), date, product, volume,
                            destination, transport, status)
        reg.add(rec)


def ask(prompt):
    return input(prompt).strip()


def cmd_add(reg):
    try:
        rec = make_shipment(
            reg.next_id(),
            ask("Дата (ГГГГ-ММ-ДД): "),
            ask(f"Продукт {sorted(PRODUCTS)}: "),
            float(ask("Объём, т: ") or 0),
            ask("Пункт назначения: "),
            ask(f"Транспорт {sorted(TRANSPORT)}: "),
            ask(f"Статус {sorted(STATUSES)}: "),
        )
    except (ValueError, KeyError) as exc:
        print(f"ошибка: {exc}")
        return
    reg.add(rec)
    print(f"добавлено id={rec['id']}")


def cmd_delete(reg):
    try:
        shipment_id = int(ask("ID для удаления: "))
    except ValueError:
        print("ID - целое число")
        return
    print("удалено" if reg.delete(shipment_id) else "такого ID нет")


def cmd_list_all(reg):
    ids = sort_by_keys(reg, reg.all_ids(), "date")
    print(table(reg, ids) if ids else "реестр пуст")
    print(f"записей: {len(ids)}")


def cmd_add_ref(reg):
    name = ask("Справочник (products/statuses/transports): ")
    if name not in DICTS:
        print("нет такого справочника")
        return
    value = ask("Значение: ")
    try:
        added = add_reference(name, value)
    except KeyError as exc:
        print(f"ошибка: {exc}")
        return
    print("добавлено" if added else "уже есть")


def cmd_remove_ref(reg):
    """Меню 8: отказ от удаления при наличии ссылок на значение."""
    name = ask("Справочник (products/statuses/transports): ")
    if name not in DICTS:
        print("нет такого справочника")
        return
    value = ask("Значение: ")
    try:
        removed, reason = reg.remove_reference(name, value)
    except KeyError as exc:
        print(f"ошибка: {exc}")
        return
    print("удалено" if removed else f"отказ: {reason}")


def cmd_edit(reg):
    """Меню 9: пустой ввод оставляет текущее значение поля."""
    try:
        shipment_id = int(ask("ID записи: "))
    except ValueError:
        print("ID - целое число")
        return

    rec = reg.get(shipment_id)
    if rec is None:
        print("запись не найдена")
        return

    fields = {}
    fields["date"] = ask(f"Дата [{rec['date']}]: ") or rec["date"]
    fields["product"] = ask(f"Продукт [{rec['product']}]: ") or rec["product"]
    volume_text = ask(f"Объём [{rec['volume']}]: ") or str(rec["volume"])
    fields["destination"] = (
        ask(f"Пункт назначения [{rec['destination']}]: ") or rec["destination"]
    )
    fields["transport"] = (
        ask(f"Транспорт [{rec['transport']}]: ") or rec["transport"]
    )
    fields["status"] = ask(f"Статус [{rec['status']}]: ") or rec["status"]

    try:
        fields["volume"] = float(volume_text)
        checked = make_shipment(
            shipment_id,
            fields["date"],
            fields["product"],
            fields["volume"],
            fields["destination"],
            fields["transport"],
            fields["status"],
        )
        reg.edit(shipment_id, **{key: value for key, value in checked.items()
                                 if key != "id"})
    except (ValueError, KeyError) as exc:
        print(f"ошибка: {exc}")
        return
    print("запись обновлена")


def cmd_search(reg):
    print("Пустой критерий = не учитывать.")
    product = ask("Продукт: ") or None
    destination = ask("Пункт назначения (подстрока): ") or None
    status = ask("Статус: ") or None
    date_from = ask("Дата с: ") or None
    date_to = ask("Дата по: ") or None
    try:
        volume_lo = float(ask("Объём от (Enter = без ограничения): ") or 0) or None
        volume_hi = float(ask("Объём до (Enter = без ограничения): ") or 0) or None
    except ValueError:
        print("объём должен быть числом")
        return

    ids = multi(
        reg,
        product=product,
        destination=destination,
        status=status,
        date_from=date_from,
        date_to=date_to,
        volume_lo=volume_lo,
        volume_hi=volume_hi,
    )
    ids = sort_by_keys(reg, ids, "date")
    print(table(reg, ids) if ids else "ничего не найдено")
    print(f"записей: {len(ids)}")


def cmd_sort(reg):
    key = ask("Ключ (id/date/product/volume/destination/transport/status) [date]: ") or "date"
    second = ask("Второй ключ (Enter = нет): ") or None
    direction = ask("Направление (asc/desc) [asc]: ") or "asc"
    try:
        ids = sort_by_keys(
            reg,
            reg.all_ids(),
            key,
            *([] if second is None else [second]),
            reverse=(direction == "desc"),
        )
    except ValueError as exc:
        print(exc)
        return
    print(table(reg, ids))


def cmd_summary(reg):
    ids = reg.all_ids()
    if not ids:
        print("реестр пуст")
        return
    result = summary(reg, ids)
    print("Объём по продуктам, т:")
    for product, tons in sorted(result["volume_by_product"].items()):
        print(f" {product:<22} {tons:,.0f}".replace(",", " "))
    print("Объём по статусам, т:")
    for status, tons in sorted(result["volume_by_status"].items()):
        print(f" {status:<12} {tons:,.0f}".replace(",", " "))
    print(
        f"Уникальных пунктов назначения: {result['unique_destinations']} "
        f"(из {result['shipments']} записей)"
    )


def cmd_export(reg):
    """Меню 0: экспорт сводки без выхода из приложения."""
    ids = reg.all_ids()
    if not ids:
        print("реестр пуст — экспорт отклонён")
        return
    if export_summary(reg, ids):
        print("сводка записана в summary.json")
    else:
        print("не удалось записать сводку")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true",
                        help="заполнить демо-набором при старте")
    parser.add_argument("--file", default="shipments.json")
    args = parser.parse_args()

    reg = Registry(args.file)
    if args.demo and not reg.records:
        seed(reg)

    menu = {
        "1": ("Добавить отгрузку", cmd_add),
        "2": ("Удалить по ID", cmd_delete),
        "3": ("Реестр (все, сортировка по дате)", cmd_list_all),
        "4": ("Поиск по критериям", cmd_search),
        "5": ("Сортировка", cmd_sort),
        "6": ("Сводка", cmd_summary),
        "7": ("Пополнить справочник", cmd_add_ref),
        "8": ("Удалить значение из справочника", cmd_remove_ref),
        "9": ("Редактировать запись", cmd_edit),
        "0": ("Экспорт сводки (summary.json)", cmd_export),
    }

    while True:
        print()
        for number, (label, _) in menu.items():
            print(f" {number}. {label}")
        print(" q. Выход")
        choice = input("> ").strip().lower()
        if choice == "q":
            break
        item = menu.get(choice)
        if item is None:
            print("нет такой команды")
            continue
        _, function = item
        function(reg)


if __name__ == "__main__":
    main()
