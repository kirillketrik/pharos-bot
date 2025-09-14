from __future__ import annotations

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Generic, Iterable, List, Optional, TypeVar

from pydantic import BaseModel

ModelT = TypeVar("ModelT", bound=BaseModel)


class JsonFileStorage(ABC, Generic[ModelT]):
    """
    Универсальное json-хранилище для любой Pydantic-модели.
    --------------------------------------------------------
    • В файле хранится список словарей.
    • При записи данные мержатся по ключу, возвращаемому `key_of`.
    • Для нестандартной сериализации/десериализации переопределите
      `_serialize_item` / `_deserialize_item`.
    """

    def __init__(self, path: str | Path) -> None:
        self._file: Path = Path(path).expanduser()

    # ------------------------------------------------------------------
    # Публичный интерфейс
    # ------------------------------------------------------------------
    def save(self, item: ModelT) -> None:
        """Сохранить один экземпляр."""
        self.save_many([item])

    def save_many(self, items: Iterable[ModelT]) -> None:
        old_data = self._read_raw()
        data: Dict[str, dict] = {self.key_of_raw(d): d for d in old_data}

        for model in items:
            data[self.key_of(model)] = self._serialize_item(model)

        self._write_raw(list(data.values()))

    def load_all(self) -> List[ModelT]:
        """Прочитать все записи."""
        return [self._deserialize_item(d) for d in self._read_raw()]

    def get(self, key: str) -> Optional[ModelT]:
        """Получить одну запись по ключу."""
        key_lower = key.lower()
        for raw in self._read_raw():
            if self.key_of_raw(raw).lower() == key_lower:
                return self._deserialize_item(raw)
        return None

    # ------------------------------------------------------------------
    # Переопределяемые точки расширения
    # ------------------------------------------------------------------
    @abstractmethod
    def key_of(self, model: ModelT) -> str:
        """Ключ, по которому происходит upsert/поиск модели."""
        ...

    def key_of_raw(self, raw: dict) -> str:
        """
        Ключ из «сырого» словаря (по умолчанию то же поле, что и `key_of`).
        Если у модели и json-словаря разные имена полей – переопределите.
        """
        return raw[self._key_field_name()]

    # ------------------------------------------------------------------
    # Сериализация / десериализация
    # ------------------------------------------------------------------
    def _serialize_item(self, model: ModelT) -> dict:
        """Переопределите, если нужна особая сериализация (SecretStr и т.д.)."""
        return model.model_dump(mode="json")

    def _deserialize_item(self, data: dict) -> ModelT:
        """Переопределите, если нужна особая десериализация."""
        return self.model_cls.model_validate(data)

    @property
    @abstractmethod
    def model_cls(self) -> type[ModelT]:
        """Pydantic-модель, которую хранит этот репозиторий."""
        ...

    # ------------------------------------------------------------------
    # Low-level
    # ------------------------------------------------------------------
    def _key_field_name(self) -> str:
        """
        Имя поля ключа в json-словаре.
        По умолчанию совпадает с именем поля в модели.
        """
        # Найдём поле, которое используется в key_of
        # (для простоты считаем, что key_of берёт model.<field>)
        dummy = self.model_cls.model_construct()
        key = self.key_of(dummy)
        for name, value in dummy.model_dump().items():
            if value == key:
                return name
        raise RuntimeError("Cannot detect key field name")

    def _read_raw(self) -> list[dict]:
        if not self._file.exists():
            return []
        with self._file.open("r", encoding="utf-8") as fp:
            return json.load(fp)

    def _write_raw(self, raw: list[dict]) -> None:
        self._file.parent.mkdir(parents=True, exist_ok=True)
        with self._file.open("w", encoding="utf-8") as fp:
            json.dump(raw, fp, ensure_ascii=False, indent=2)
