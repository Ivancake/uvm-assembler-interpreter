"""Сохранение выбранного диапазона памяти УВМ в формате XML."""

from xml.etree import ElementTree as ET

if __package__:
    from .memory import validate_address
else:
    from memory import validate_address


def validate_range(start, end):
    """Проверить включительные границы диапазона дампа памяти."""
    validate_address(start)
    validate_address(end)
    if end < start:
        raise ValueError("Конец диапазона не может быть меньше начала.")


def create_dump(memory, start, end):
    """Описать все ячейки диапазона, включая нули и конечный адрес."""
    validate_range(start, end)
    root = ET.Element("memory", start=str(start), end=str(end))
    for address in range(start, end + 1):
        ET.SubElement(root, "cell", address=str(address)).text = str(
            memory.read(address)
        )
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    return tree


def write_dump(path, memory, start, end):
    """Записать итоговый XML-дамп в UTF-8 после успешного исполнения."""
    tree = create_dump(memory, start, end)
    try:
        tree.write(path, encoding="utf-8", xml_declaration=True)
    except OSError as error:
        raise ValueError("Не удалось записать XML-дамп памяти.") from error
