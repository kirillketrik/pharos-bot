from __future__ import annotations

from datetime import datetime, timedelta
from typing import List, Optional

from pydantic import BaseModel, Field, model_validator

from app.enums import ActivityType

_DEFAULT_REQUIRED = 91  # для всех, кроме NFT
_REQUIRED_BY_TYPE = {
    ActivityType.NFT: 0,  # исключение
}


class ActivityStats(BaseModel):
    type: ActivityType
    completed: int = Field(0, ge=0)
    required: Optional[int] = Field(
        default=None, ge=0,
        description="Ожидаемое количество выполнений задачи"
    )

    @model_validator(mode="after")
    @classmethod
    def _fill_required(cls, self_: "ActivityStats") -> "ActivityStats":
        if self_.required is None:
            self_.required = _REQUIRED_BY_TYPE.get(self_.type, _DEFAULT_REQUIRED)
        return self_

    @property
    def progress(self) -> str:
        return '{}/{}'.format(self.completed + 1, self.required)


class WalletStats(BaseModel):
    wallet_address: str
    points: int = 0
    activities: List[ActivityStats] = Field(default_factory=list)
    updated_at: datetime = Field(default_factory=datetime.now)

    @property
    def fresh(self) -> bool:
        return self.updated_at + timedelta(hours=1) > datetime.now()

    def edit_activity(self, activity_stats: ActivityStats) -> None:
        for activity in self.activities:
            if activity.type == activity_stats.type:
                activity.completed = activity_stats.completed
