from django.db import models


class Stage(models.TextChoices):
    WISHLIST = "wishlist", "Wishlist"
    APPLIED = "applied", "Applied"
    SCREENING = "screening", "Screening"
    INTERVIEW = "interview", "Interview"
    OFFER = "offer", "Offer"
    REJECTED = "rejected", "Rejected"
    WITHDRAWN = "withdrawn", "Withdrawn"


ACTIVE_STAGES = [Stage.APPLIED, Stage.SCREENING, Stage.INTERVIEW]
CLOSED_STAGES = [Stage.OFFER, Stage.REJECTED, Stage.WITHDRAWN]
# The order the funnel is counted in. Rejected/withdrawn are exits, not steps.
FUNNEL = [Stage.APPLIED, Stage.SCREENING, Stage.INTERVIEW, Stage.OFFER]


class Application(models.Model):
    company = models.CharField(max_length=120)
    position = models.CharField(max_length=120)
    url = models.URLField(blank=True)
    location = models.CharField(max_length=120, blank=True)
    remote = models.BooleanField(default=False)
    salary_min = models.PositiveIntegerField(null=True, blank=True)
    salary_max = models.PositiveIntegerField(null=True, blank=True)
    currency = models.CharField(max_length=3, default="USD")
    source = models.CharField(max_length=40, blank=True)  # LinkedIn, Djinni, referral...
    stage = models.CharField(max_length=10, choices=Stage.choices, default=Stage.WISHLIST, db_index=True)
    position_in_stage = models.PositiveIntegerField(default=0)  # card order on the board
    applied_on = models.DateField(null=True, blank=True)
    next_action = models.CharField(max_length=200, blank=True)
    next_action_on = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    stage_changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["stage", "position_in_stage", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(salary_min__isnull=True)
                | models.Q(salary_max__isnull=True)
                | models.Q(salary_max__gte=models.F("salary_min")),
                name="salary_range_valid",
            )
        ]

    def __str__(self) -> str:
        return f"{self.position} at {self.company}"


class StageChange(models.Model):
    """History of moves. Funnel numbers come from here, not from the current stage,
    so an application rejected after an interview still counts as "reached interview"."""

    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="changes")
    from_stage = models.CharField(max_length=10, choices=Stage.choices, blank=True)
    to_stage = models.CharField(max_length=10, choices=Stage.choices)
    changed_at = models.DateTimeField()

    class Meta:
        ordering = ["changed_at", "id"]
