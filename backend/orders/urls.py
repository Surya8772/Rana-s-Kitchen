from django.urls import path

from . import views

urlpatterns = [
    path("orders/", views.OrderListCreateView.as_view(), name="order-list"),
    path("orders/<int:pk>/", views.OrderDetailView.as_view(), name="order-detail"),
    path(
        "orders/<int:pk>/status/",
        views.OrderStatusTransitionView.as_view(),
        name="order-status",
    ),
    path("kitchen/", views.kitchen_dashboard, name="kitchen-dashboard"),
    path("orders/stream/", views.order_stream, name="order-stream"),
]
