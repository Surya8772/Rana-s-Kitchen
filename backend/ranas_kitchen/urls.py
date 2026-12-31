"""ranas_kitchen URL Configuration"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

from restaurant.views import ApiIndexView, HealthView
from orders import views as orders_views

admin.site.site_header = "RANA's Kitchen Admin"
admin.site.site_title = "RANA's Kitchen Admin"
admin.site.index_title = "Kitchen management"

urlpatterns = [
    path("", ApiIndexView.as_view(), name="api-index"),
    path("admin/", admin.site.urls),
    path("health/", HealthView.as_view(), name="health"),
    path("kitchen/", orders_views.kitchen_dashboard, name="kitchen-dashboard"),
    path("api/v1/", include("restaurant.urls")),
    path("api/v1/", include("menu.urls")),
    path("api/v1/", include("tables.urls")),
    path("api/v1/", include("orders.urls")),
    path("api/v1/", include("billing.urls")),
    path("api/v1/", include("staff.urls")),
    path("api/v1/", include("offers.urls")),
    path("api/v1/", include("reviews.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
else:
    urlpatterns += [
        re_path(
            r"^media/(?P<path>.*)$",
            serve,
            {"document_root": settings.MEDIA_ROOT},
        ),
    ]
