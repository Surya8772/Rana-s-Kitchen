from django.urls import path

from . import admin_views
from .views import MenuItemAvailabilityView, MenuView

urlpatterns = [
    path("menu/", MenuView.as_view(), name="menu"),
    path(
        "menu/items/<int:pk>/availability/",
        MenuItemAvailabilityView.as_view(),
        name="menu-item-availability",
    ),
    path("admin/menu/", admin_views.AdminMenuOverviewView.as_view(), name="admin-menu-overview"),
    path(
        "admin/menu/categories/",
        admin_views.AdminCategoryListCreateView.as_view(),
        name="admin-menu-category-create",
    ),
    path(
        "admin/menu/categories/<int:pk>/",
        admin_views.AdminCategoryDetailView.as_view(),
        name="admin-menu-category-detail",
    ),
    path(
        "admin/menu/items/",
        admin_views.AdminMenuItemListCreateView.as_view(),
        name="admin-menu-item-create",
    ),
    path(
        "admin/menu/items/bulk-price/",
        admin_views.AdminBulkPriceAdjustView.as_view(),
        name="admin-menu-bulk-price",
    ),
    path(
        "admin/menu/items/reorder/",
        admin_views.AdminReorderItemsView.as_view(),
        name="admin-menu-reorder",
    ),
    path(
        "admin/menu/items/<int:pk>/",
        admin_views.AdminMenuItemDetailView.as_view(),
        name="admin-menu-item-detail",
    ),
    path(
        "admin/menu/items/<int:pk>/image/",
        admin_views.AdminMenuItemImageView.as_view(),
        name="admin-menu-item-image",
    ),
    path(
        "admin/menu/items/<int:pk>/revert-image/",
        admin_views.AdminMenuItemRevertImageView.as_view(),
        name="admin-menu-item-revert-image",
    ),
]
