from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field

from app.enums import ActivityType


class PlanItem(BaseModel):
    activity: ActivityType
    todo: int = Field(..., ge=1)


class WalletPlan(BaseModel):
    items: List[PlanItem]
