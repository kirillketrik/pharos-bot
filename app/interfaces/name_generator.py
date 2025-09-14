from abc import ABC, abstractmethod
from typing import List


class NameGenerator(ABC):
    """
    Интерфейс для генераторов имён.
    """

    @abstractmethod
    def get_name(self) -> str:
        """Вернуть новое сгенерированное имя."""
        pass

    def get_many(self, count: int = 1) -> List[str]:
        """Вернуть список имён."""
        return [self.get_name() for _ in range(count)]
