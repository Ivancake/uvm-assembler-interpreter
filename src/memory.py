"""Общая адресуемая память команд и целочисленных данных УВМ."""

if __package__:
    from .instructions import ADDRESS_BITS
else:
    from instructions import ADDRESS_BITS


MEMORY_SIZE = 1 << ADDRESS_BITS
MIN_ADDRESS = 0
MIN_VALUE = 0
MAX_BYTE = 255


def validate_address(address):
    """Проверить целочисленный адрес в 28-битном пространстве памяти."""
    if type(address) is not int:
        raise ValueError("Адрес памяти должен быть целым числом.")
    if not MIN_ADDRESS <= address < MEMORY_SIZE:
        raise ValueError(
            f"Адрес памяти должен быть от {MIN_ADDRESS} до {MEMORY_SIZE - 1}."
        )


class Memory:
    """Хранить код и данные в общих ячейках; незаписанные ячейки равны нулю."""

    def __init__(self, program=b""):
        """Разместить байты программы с адреса ноль без огромного массива."""
        if not isinstance(program, (bytes, bytearray)):
            raise ValueError("Машинная программа должна быть байтами.")
        if len(program) > MEMORY_SIZE:
            raise ValueError("Машинная программа не помещается в память.")
        self.program_size = len(program)
        self._cells = {
            address: value for address, value in enumerate(program) if value
        }

    def read(self, address):
        """Прочитать целое значение общей ячейки по проверенному адресу."""
        validate_address(address)
        return self._cells.get(address, 0)

    def write(self, address, value):
        """Записать неотрицательное целое без усечения до одного байта."""
        validate_address(address)
        if type(value) is not int or value < MIN_VALUE:
            raise ValueError(
                "Значение памяти должно быть неотрицательным целым."
            )
        if value:
            self._cells[address] = value
        else:
            self._cells.pop(address, None)

    def read_code_byte(self, address):
        """Прочитать байт команды из той же памяти, где хранятся данные."""
        value = self.read(address)
        if value > MAX_BYTE:
            raise ValueError(f"Ячейка команды {address} не содержит байт.")
        return value
