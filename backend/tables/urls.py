from django.urls import path

from . import views

urlpatterns = [
    path("tables/validate/<str:token>/", views.ValidateTableView.as_view(), name="validate-table"),
    path("sessions/", views.SessionCreateView.as_view(), name="create-session"),
    path("sessions/me/", views.SessionCurrentView.as_view(), name="current-session"),
    path("sessions/close/", views.SessionCloseView.as_view(), name="close-session"),
    path("admin/tables/qrs/", views.AdminTableQrsView.as_view(), name="admin-table-qrs"),
]
