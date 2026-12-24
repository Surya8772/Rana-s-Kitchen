from rest_framework import serializers

from .models import Banner, Offer


class OfferSerializer(serializers.ModelSerializer):
    applicable_item_ids = serializers.PrimaryKeyRelatedField(
        source="applicable_items", many=True, read_only=True
    )
    applicable_category_ids = serializers.PrimaryKeyRelatedField(
        source="applicable_categories", many=True, read_only=True
    )

    class Meta:
        model = Offer
        fields = [
            "id",
            "name",
            "discount_type",
            "discount_value",
            "min_order_paise",
            "valid_from",
            "valid_until",
            "applicable_item_ids",
            "applicable_category_ids",
            "is_active",
            "created_at",
        ]


class BannerSerializer(serializers.ModelSerializer):
    state = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    cta_item_slug = serializers.CharField(source="cta_item.slug", read_only=True, default=None)
    cta_category_slug = serializers.CharField(source="cta_category.slug", read_only=True, default=None)

    class Meta:
        model = Banner
        fields = [
            "id",
            "title",
            "subtitle",
            "discount_label",
            "image_url",
            "layout",
            "theme_variant",
            "cta_type",
            "cta_item",
            "cta_item_slug",
            "cta_category",
            "cta_category_slug",
            "offer",
            "starts_at",
            "ends_at",
            "priority",
            "is_active",
            "state",
            "created_at",
        ]

    def get_state(self, obj) -> str:
        return obj.computed_state()

    def get_image_url(self, obj) -> str | None:
        return obj.image.url if obj.image else None
