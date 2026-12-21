from rest_framework import serializers

from .models import Category, MenuItem


class MenuItemSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = MenuItem
        fields = [
            "id",
            "slug",
            "name",
            "description",
            "price_paise",
            "is_available",
            "spice_level",
            "is_jain_friendly",
            "image",
            "image_is_placeholder",
            "sort_order",
            "image_url",
        ]
        read_only_fields = ["id", "image_url"]

    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.image.url)
        return None


class CategorySerializer(serializers.ModelSerializer):
    items = MenuItemSerializer(many=True, read_only=True)

    class Meta:
        model = Category
        fields = ["id", "slug", "name", "sort_order", "items"]
