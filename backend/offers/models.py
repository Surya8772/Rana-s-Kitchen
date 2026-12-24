from django.db import models
from django.db.models import CheckConstraint, Q
from django.utils import timezone


class Offer(models.Model):
    """Server-side discount rule applied at bill generation."""

    TYPE_PERCENT = "percent"
    TYPE_FLAT = "flat"
    TYPE_CHOICES = [
        (TYPE_PERCENT, "Percentage"),
        (TYPE_FLAT, "Flat amount (paise)"),
    ]

    name = models.CharField(max_length=120)
    discount_type = models.CharField(
        max_length=16, choices=TYPE_CHOICES, default=TYPE_PERCENT
    )
    discount_value = models.PositiveIntegerField()
    min_order_paise = models.PositiveIntegerField(default=0)
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()
    applicable_items = models.ManyToManyField(
        "menu.MenuItem", blank=True, related_name="offers"
    )
    applicable_categories = models.ManyToManyField(
        "menu.Category", blank=True, related_name="offers"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            CheckConstraint(check=Q(discount_value__gt=0), name="offer_discount_positive"),
        ]
        verbose_name = "Offer"
        verbose_name_plural = "Offers"

    def is_valid_at(self, dt=None) -> bool:
        now = dt or timezone.now()
        return self.is_active and self.valid_from <= now <= self.valid_until

    def __str__(self):
        return self.name


class Banner(models.Model):
    """Promotional banner shown in the customer UI offer slot."""

    LAYOUT_TYPOGRAPHIC = "typographic"
    LAYOUT_IMAGE = "image"
    LAYOUT_CHOICES = [
        (LAYOUT_TYPOGRAPHIC, "Typographic"),
        (LAYOUT_IMAGE, "Image"),
    ]

    THEME_INK = "ink"
    THEME_LEAF = "leaf"
    THEME_TURMERIC = "turmeric"
    THEME_CLAY = "clay"
    THEME_CHOICES = [
        (THEME_INK, "Ink (Dark)"),
        (THEME_LEAF, "Leaf Green"),
        (THEME_TURMERIC, "Turmeric"),
        (THEME_CLAY, "Clay"),
    ]

    CTA_NONE = "none"
    CTA_ITEM = "item"
    CTA_CATEGORY = "category"
    CTA_CHOICES = [
        (CTA_NONE, "None"),
        (CTA_ITEM, "Menu item"),
        (CTA_CATEGORY, "Category"),
    ]

    title = models.CharField(max_length=120)
    subtitle = models.CharField(max_length=240, blank=True, default="")
    discount_label = models.CharField(max_length=60, blank=True, default="")
    image = models.ImageField(upload_to="banners/", blank=True, null=True)
    layout = models.CharField(
        max_length=20, choices=LAYOUT_CHOICES, default=LAYOUT_TYPOGRAPHIC
    )
    theme_variant = models.CharField(
        max_length=20, choices=THEME_CHOICES, default=THEME_INK
    )
    cta_type = models.CharField(
        max_length=16, choices=CTA_CHOICES, default=CTA_NONE
    )
    cta_item = models.ForeignKey(
        "menu.MenuItem", on_delete=models.SET_NULL, null=True, blank=True
    )
    cta_category = models.ForeignKey(
        "menu.Category", on_delete=models.SET_NULL, null=True, blank=True
    )
    offer = models.ForeignKey(
        Offer, on_delete=models.SET_NULL, null=True, blank=True, related_name="banners"
    )
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    priority = models.IntegerField(default=0)
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-priority", "-created_at"]
        verbose_name = "Banner"
        verbose_name_plural = "Banners"

    def computed_state(self, dt=None) -> str:
        now = dt or timezone.now()
        if not self.is_active:
            return "draft"
        if now < self.starts_at:
            return "scheduled"
        if now > self.ends_at:
            return "expired"
        return "live"

    def __str__(self):
        return f"{self.title} ({self.computed_state()})"
