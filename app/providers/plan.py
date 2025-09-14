from __future__ import annotations

from app.interfaces import PlanProvider
from app.models import WalletStats, PlanItem, WalletPlan
from app.utils.activity import TYPE_TO_CLASS


class DefaultPlanProvider(PlanProvider):
    def build_plan(self, stats: WalletStats) -> WalletPlan:
        plan = WalletPlan(items=[])

        for activity in stats.activities:
            if TYPE_TO_CLASS.get(activity.type):
                todo = activity.required - activity.completed

                if todo > 0:
                    plan.items.append(
                        PlanItem(
                            activity=activity.type,
                            todo=todo,
                        )
                    )

        return plan
