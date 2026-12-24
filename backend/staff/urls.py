from django.urls import path

from . import history_views, views

urlpatterns = [
    path("staff/login/", views.StaffLoginView.as_view(), name="staff-login"),
    path("staff/logout/", views.StaffLogoutView.as_view(), name="staff-logout"),
    path("staff/me/", views.StaffMeView.as_view(), name="staff-me"),
    path(
        "staff/change-password/",
        views.StaffChangePasswordView.as_view(),
        name="staff-change-password",
    ),
    path("admin/staff/", views.AdminStaffListCreateView.as_view(), name="admin-staff-list"),
    path(
        "admin/staff/<int:pk>/",
        views.AdminStaffDetailView.as_view(),
        name="admin-staff-detail",
    ),
    path("admin/settings/", views.AdminSettingsView.as_view(), name="admin-settings"),
    path(
        "admin/analytics/",
        history_views.AdminAnalyticsView.as_view(),
        name="admin-analytics",
    ),
    path(
        "admin/history/orders/<int:pk>/",
        history_views.AdminOrderDetailView.as_view(),
        name="admin-history-order-detail",
    ),
    path(
        "admin/history/bills/<int:pk>/",
        history_views.AdminBillDetailView.as_view(),
        name="admin-history-bill-detail",
    ),
    path(
        "admin/history/<str:kind>/",
        history_views.AdminHistoryView.as_view(),
        name="admin-history",
    ),
]
