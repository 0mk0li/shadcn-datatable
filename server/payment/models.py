from django.db import models
from uuid import uuid7


class Payments(models.Model):
    class Status(models.TextChoices):
        SUCCESS = "success"
        PENDING = "pending"
        PROCESSING = "processing"
        FAILED = "failed"

    payment_id = models.UUIDField(
        editable=False, default=uuid7, unique=True, primary_key=True
    )
    amount = models.BigIntegerField()
    status = models.CharField(
        max_length=11, choices=Status.choices, default=Status.PROCESSING
    )
    email = models.EmailField(max_length=255)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
