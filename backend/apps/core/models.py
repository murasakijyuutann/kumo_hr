from django.db import models
from django.utils import timezone

from .managers import ActiveManager


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SoftDeleteModel(models.Model):
    deleted_at = models.DateField(null=True, blank=True, db_index=True)

    objects = ActiveManager()
    all_objects = models.Manager()  # noqa: DJ012

    class Meta:
        abstract = True

    def soft_delete(self, on=None):
        self.deleted_at = on or timezone.localdate()
        self.save(update_fields=["deleted_at"])


class ErrorLog(models.Model):
    """No foreign keys, so rows survive member deletion and record pre-login errors."""

    occurred_at = models.DateTimeField(default=timezone.now, db_index=True)
    user_id = models.IntegerField(null=True, blank=True)
    source = models.CharField(max_length=100)
    path = models.CharField(max_length=500, blank=True, default="")
    method = models.CharField(max_length=10, blank=True, default="")
    error_class = models.CharField(max_length=200)
    message = models.TextField()
    traceback = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-occurred_at"]

    def __str__(self):
        return f"{self.occurred_at:%Y-%m-%d %H:%M} {self.error_class}"