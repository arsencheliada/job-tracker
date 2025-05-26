from datetime import timedelta

import pytest
from django.utils import timezone

from jobs.models import Application, StageChange

pytestmark = pytest.mark.django_db


def test_create_defaults_to_wishlist(create):
    app = create()
    assert app["stage"] == "wishlist" and app["applied_on"] is None and app["stale"] is False


def test_create_in_applied_sets_date(create):
    assert create(stage="applied")["applied_on"] == timezone.localdate().isoformat()


def test_salary_validation(api, create):
    r = api.post("/api/applications/", {"company": "A", "position": "B", "salary_min": 3000, "salary_max": 2000}, format="json")
    assert r.status_code == 400 and "salary_max" in r.json()
    app = create(salary_min=2000, salary_max=3000)
    r = api.patch(f"/api/applications/{app['id']}/", {"salary_max": 1000}, format="json")
    assert r.status_code == 400


def test_stage_changes_only_through_move(api, create):
    app = create()
    r = api.patch(f"/api/applications/{app['id']}/", {"stage": "offer"}, format="json")
    assert r.status_code == 400


def test_move_records_history_and_applied_date(api, create, move):
    app = create()
    move(app["id"], "applied")
    move(app["id"], "screening")
    detail = api.get(f"/api/applications/{app['id']}/").json()
    assert detail["stage"] == "screening"
    assert detail["applied_on"] == timezone.localdate().isoformat()
    assert [(c["from_stage"], c["to_stage"]) for c in detail["changes"]] == [
        ("", "wishlist"), ("wishlist", "applied"), ("applied", "screening")
    ]


def test_card_order_within_column(create, move, board):
    a = create("A", stage="applied")
    create("B", stage="applied")
    c = create("C", stage="applied")
    assert board("applied") == ["A", "B", "C"]
    move(c["id"], "applied", index=0)
    assert board("applied") == ["C", "A", "B"]
    move(a["id"], "applied", index=99)  # clamped to the end
    assert board("applied") == ["C", "B", "A"]
    positions = sorted(Application.objects.filter(stage="applied").values_list("position_in_stage", flat=True))
    assert positions == [1, 2, 3]  # dense, no gaps


def test_move_to_other_column_at_index(create, move, board):
    create("A", stage="screening")
    create("B", stage="screening")
    x = create("X", stage="applied")
    move(x["id"], "screening", index=1)
    assert board("screening") == ["A", "X", "B"]
    assert board("applied") == []


def test_move_validation(move, create):
    app = create()
    assert move(app["id"], "hired").status_code == 400
    assert move(999, "applied").status_code == 404


def test_stale_after_two_weeks(api, create):
    app = create(stage="applied")
    Application.objects.filter(pk=app["id"]).update(stage_changed_at=timezone.now() - timedelta(days=15))
    assert api.get(f"/api/applications/{app['id']}/").json()["stale"] is True
    Application.objects.filter(pk=app["id"]).update(stage="offer")
    assert api.get(f"/api/applications/{app['id']}/").json()["stale"] is False  # closed stages never go stale


def test_funnel_counts_history_not_current_stage(api, create, move):
    a = create("A", stage="applied")
    b = create("B", stage="applied")
    c = create("C", stage="applied")
    create("D", stage="applied")
    move(a["id"], "screening"); move(a["id"], "interview"); move(a["id"], "rejected")  # noqa: E702
    move(b["id"], "screening"); move(b["id"], "interview"); move(b["id"], "offer")  # noqa: E702
    move(c["id"], "screening")
    stats = api.get("/api/stats/").json()
    assert [(s["stage"], s["count"], s["conversion"]) for s in stats["steps"]] == [
        ("applied", 4, None), ("screening", 3, 75.0), ("interview", 2, 66.7), ("offer", 1, 50.0)
    ]
    assert stats["rejected"] == 1 and stats["active"] == 2


def test_skipping_stages_still_counts_earlier_ones(api, create, move):
    app = create("Referral Inc", stage="applied")
    move(app["id"], "offer")
    steps = {s["stage"]: s["count"] for s in api.get("/api/stats/").json()["steps"]}
    assert steps == {"applied": 1, "screening": 1, "interview": 1, "offer": 1}


def test_avg_days_to_first_reply(api, create, move):
    app = create(stage="applied")
    move(app["id"], "screening")
    now = timezone.now()
    StageChange.objects.filter(application_id=app["id"], to_stage="applied").update(changed_at=now - timedelta(days=6))
    StageChange.objects.filter(application_id=app["id"], to_stage="screening").update(changed_at=now - timedelta(days=2))
    assert api.get("/api/stats/").json()["avg_days_to_first_reply"] == 4.0


def test_upcoming_actions(api, create):
    today = timezone.localdate()
    create("Soon", next_action="Send test task", next_action_on=(today + timedelta(days=1)).isoformat())
    create("Overdue", next_action="Follow up", next_action_on=(today - timedelta(days=2)).isoformat())
    create("Later", next_action="Call", next_action_on=(today + timedelta(days=10)).isoformat())
    assert [a["company"] for a in api.get("/api/upcoming/").json()] == ["Overdue", "Soon"]


def test_search_and_filters(api, create):
    create("Grammarly", "Python Engineer", remote=True, source="LinkedIn")
    create("MacPaw", "Frontend Engineer", source="Djinni")
    assert [a["company"] for a in api.get("/api/applications/?search=python").json()] == ["Grammarly"]
    assert [a["company"] for a in api.get("/api/applications/?remote=true").json()] == ["Grammarly"]
    assert [a["company"] for a in api.get("/api/applications/?source=Djinni").json()] == ["MacPaw"]


def test_csv_export(api, create):
    create("Grammarly", "Python Engineer", salary_min=3000, salary_max=4500)
    lines = api.get("/api/applications/export/").content.decode().splitlines()
    assert lines[0].startswith("company,position,stage")
    assert lines[1].startswith("Grammarly,Python Engineer,wishlist")


def test_seed_command(api):
    from django.core.management import call_command

    call_command("seed_jobs")
    call_command("seed_jobs")
    assert Application.objects.count() == 8
    stats = api.get("/api/stats/").json()
    assert stats["steps"][0]["count"] == 7 and stats["steps"][-1]["count"] == 1
    assert stats["avg_days_to_first_reply"] == 4.0
    assert len(api.get("/api/upcoming/").json()) == 1
