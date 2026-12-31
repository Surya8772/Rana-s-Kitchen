from django.db import models
from django.db.models import CheckConstraint, Q

from tables.models import TableSession


class Review(models.Model):
    """Customer-submitted rating and comment for the restaurant."""

    table_session = models.ForeignKey(
        TableSession,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviews",
    )
    customer_name = models.CharField(max_length=80, blank=True, default="")
    rating = models.PositiveSmallIntegerField()
    comment = models.CharField(max_length=1000, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            CheckConstraint(
                check=Q(rating__gte=1) & Q(rating__lte=5),
                name="review_rating_range",
            ),
        ]
        indexes = [
            models.Index(fields=["created_at"], name="review_created_at_idx"),
        ]
        verbose_name = "Review"
        verbose_name_plural = "Reviews"

    def __str__(self):
        return f"Review {self.pk} ({self.rating}/5)"
