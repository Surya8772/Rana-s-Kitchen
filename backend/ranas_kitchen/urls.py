"""ranas_kitchen URL Configuration"""
from django.contrib import admin
from django.urls import path, include

from restaurant.views import ApiIndexView, HealthView

urlpatterns = [
    path("", ApiIndexView.as_view(), name="api-index"),
    path("admin/", admin.site.urls),
    path("health/", HealthView.as_view(), name="health"),
    path("api/v1/", include("restaurant.urls")),
    path("api/v1/", include("menu.urls")),
    path("api/v1/", include("tables.urls")),
    path("api/v1/", include("orders.urls")),
]
