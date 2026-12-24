from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import CheckConstraint, Q


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name = "Category"
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="items"
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200)
    description = models.TextField(blank=True, default="")
    price_paise = models.PositiveIntegerField()
    is_available = models.BooleanField(default=True)
    spice_level = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(3)],
    )
    is_jain_friendly = models.BooleanField(default=False)
    image = models.ImageField(upload_to="food/", blank=True, null=True)
    image_is_placeholder = models.BooleanField(default=True)
    is_archived = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "name"]
        constraints = [
            CheckConstraint(
                check=Q(price_paise__gt=0),
                name="menuitem_price_positive",
            ),
            models.UniqueConstraint(
                fields=["category", "slug"],
                name="unique_menuitem_category_slug",
            ),
        ]
        verbose_name = "Menu item"
        verbose_name_plural = "Menu items"

    def __str__(self):
        return self.name


class MenuAuditLog(models.Model):
    """Audit trail of price and availability changes on menu items."""

    item = models.ForeignKey(
        MenuItem, on_delete=models.CASCADE, related_name="audit_logs"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    field_name = models.CharField(max_length=32)
    old_value = models.CharField(max_length=100)
    new_value = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "Menu audit log"
        verbose_name_plural = "Menu audit logs"

    def __str__(self):
        return f"{self.item.name}: {self.field_name} {self.old_value} -> {self.new_value}"

