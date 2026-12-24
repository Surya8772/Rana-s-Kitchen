from django.db import models


class RestaurantSettings(models.Model):
    """Singleton settings for the restaurant. Only one row may exist."""

    name = models.CharField(max_length=200)
    tagline = models.CharField(max_length=200, blank=True, default="")
    address = models.CharField(max_length=300)
    phone = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    gst_number = models.CharField(max_length=30, blank=True, null=True)
    fssai_number = models.CharField(max_length=30, blank=True, null=True)
    gst_rate_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
        help_text="GST rate in percent, e.g. 5.00. Leave empty until confirmed.",
    )
    gst_inclusive = models.BooleanField(
        default=False,
        help_text="Whether menu prices already include GST.",
    )
    default_idle_timeout_minutes = models.PositiveIntegerField(
        default=240,
        help_text="Default table session idle timeout in minutes.",
    )
    table_pin_enabled = models.BooleanField(
        default=False,
        help_text="Require a 4-digit PIN when customers join a table session.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Restaurant settings"
        verbose_name_plural = "Restaurant settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        pass

    @classmethod
    def load(cls):
        return cls.objects.filter(pk=1).first()

    def __str__(self):
        return self.name
