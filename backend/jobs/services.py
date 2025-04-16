from datetime import date, timedelta

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from .models import ACTIVE_STAGES, FUNNEL, Application, Stage, StageChange

STALE_AFTER = timedelta(days=14)


@transaction.atomic
def create_application(**data) -> Application:
    now = timezone.now()
    stage = data.get("stage", Stage.WISHLIST)
    if stage != Stage.WISHLIST and not data.get("applied_on"):
        data["applied_on"] = now.date()
    last = Application.objects.filter(stage=stage).aggregate(m=Max("position_in_stage"))["m"]
    app = Application.objects.create(**data, position_in_stage=(last or 0) + 1, stage_changed_at=now)
    StageChange.objects.create(application=app, from_stage="", to_stage=stage, changed_at=now)
    return app


@transaction.atomic
def move(app: Application, stage: str, index: int | None = None) -> Application:
    """Move a card to a stage (and a position in that column). Re-numbers the column so order stays dense."""
    now = timezone.now()
    app = Application.objects.select_for_update().get(pk=app.pk)
    if stage != app.stage:
        StageChange.objects.create(application=app, from_stage=app.stage, to_stage=stage, changed_at=now)
        if app.stage == Stage.WISHLIST and stage != Stage.WISHLIST and not app.applied_on:
            app.applied_on = now.date()
        app.stage = stage
        app.stage_changed_at = now

    column = list(Application.objects.filter(stage=stage).exclude(pk=app.pk).order_by("position_in_stage", "-id"))
    index = len(column) if index is None else max(0, min(index, len(column)))
    column.insert(index, app)
    for i, item in enumerate(column, start=1):
        item.position_in_stage = i
    app.save()
    Application.objects.bulk_update([c for c in column if c.pk != app.pk], ["position_in_stage"])
    return app


def is_stale(app: Application, now=None) -> bool:
    """Waiting for an answer for two weeks: time to follow up."""
    now = now or timezone.now()
    return app.stage in ACTIVE_STAGES and now - app.stage_changed_at >= STALE_AFTER


def funnel() -> dict:
    reached: dict[str, set[int]] = {s: set() for s in FUNNEL}
    for change in StageChange.objects.filter(to_stage__in=FUNNEL).values("application_id", "to_stage"):
        reached[change["to_stage"]].add(change["application_id"])
    # Reaching a later stage implies the earlier ones (an offer straight from a referral still "applied").
    for i in range(len(FUNNEL) - 2, -1, -1):
        reached[FUNNEL[i]] |= reached[FUNNEL[i + 1]]

    steps = []
    for i, stage in enumerate(FUNNEL):
        count = len(reached[stage])
        prev = len(reached[FUNNEL[i - 1]]) if i else None
        steps.append({
            "stage": stage,
            "count": count,
            "conversion": round(count * 100 / prev, 1) if prev else None,
        })

    first_reply_days = []
    for app_id in reached[Stage.APPLIED]:
        changes = list(StageChange.objects.filter(application_id=app_id).values("to_stage", "changed_at"))
        applied = next((c["changed_at"] for c in changes if c["to_stage"] == Stage.APPLIED), None)
        reply = next(
            (c["changed_at"] for c in changes if c["to_stage"] not in (Stage.APPLIED, Stage.WISHLIST, Stage.WITHDRAWN)
             and applied and c["changed_at"] > applied),
            None,
        )
        if applied and reply:
            first_reply_days.append((reply - applied).total_seconds() / 86400)

    return {
        "steps": steps,
        "rejected": Application.objects.filter(stage=Stage.REJECTED).count(),
        "active": Application.objects.filter(stage__in=ACTIVE_STAGES).count(),
        "avg_days_to_first_reply": round(sum(first_reply_days) / len(first_reply_days), 1) if first_reply_days else None,
    }


def upcoming(days: int = 3, today: date | None = None) -> list[Application]:
    today = today or timezone.localdate()
    return list(
        Application.objects.filter(next_action_on__isnull=False, next_action_on__lte=today + timedelta(days=days))
        .exclude(stage__in=[Stage.REJECTED, Stage.WITHDRAWN])
        .order_by("next_action_on")
    )
