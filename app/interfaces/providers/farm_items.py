from abc import ABC
from typing import List

from app.models import FarmItem


class FarmItemsProvider(ABC):
    def get_farm_items(
            self
    ) -> List[FarmItem]:
        ...
