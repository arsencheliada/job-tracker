from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from jobs import services
from jobs.models import Application, StageChange

# company, position, source, path of stages, days ago it started
DEMO = [
    ("Grammarly", "Python Engineer", "LinkedIn", ["applied", "screening", "interview"], 20),
    ("MacPaw", "Full-Stack Developer", "Djinni", ["applied", "rejected"], 25),
    ("Preply", "Backend Engineer (Django)", "Referral", ["applied", "screening", "interview", "offer"], 30),
    ("Readdle", "Frontend Engineer (React)", "Company site", ["applied"], 18),
    ("SoftServe", "Middle Python Developer", "Djinni", ["applied", "screening"], 6),
    ("EPAM", "Full-Stack Python/React", "LinkedIn", ["applied"], 3),
    ("Ajax Systems", "Backend Developer", "DOU", ["wishlist"], 1),
    ("Uklon", "Python Developer", "Djinni", ["applied", "screening", "rejected"], 15),
]


class Command(BaseCommand):
    help = "Create demo applications with realistic history (skips if any exist)."

    def handle(self, *args, **options):
        if Application.objects.exists():
            self.stdout.write("Applications already exist, skipping.")
            return
        now = timezone.now()
        for company, position, source, path, days_ago in DEMO:
            app = services.create_application(company=company, position=position, source=source, stage=path[0])
            start = now - timedelta(days=days_ago)
            Application.objects.filter(pk=app.pk).update(applied_on=start.date() if path[0] != "wishlist" else None)
            StageChange.objects.filter(application=app).update(changed_at=start)
            for i, stage in enumerate(path[1:], start=1):
                services.move(app, stage)
                at = start + timedelta(days=4 * i)
                StageChange.objects.filter(application=app, to_stage=stage).update(changed_at=at)
            last = start + timedelta(days=4 * (len(path) - 1))
            Application.objects.filter(pk=app.pk).update(stage_changed_at=last)
        Application.objects.filter(company="Grammarly").update(
            next_action="Technical interview", next_action_on=timezone.localdate() + timedelta(days=1))
        self.stdout.write(self.style.SUCCESS(f"Created {len(DEMO)} applications."))
