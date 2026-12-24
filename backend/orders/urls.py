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
    path(
        "orders/<int:pk>/cancel/",
        views.OrderCustomerCancelView.as_view(),
        name="order-customer-cancel",
    ),
    path("tables/call-waiter/", views.WaiterCallCreateView.as_view(), name="call-waiter"),
    path("counter/alerts/", views.WaiterCallListView.as_view(), name="counter-alerts"),
    path(
        "counter/alerts/<int:pk>/ack/",
        views.WaiterCallAckView.as_view(),
        name="counter-alert-ack",
    ),
    path("kitchen/", views.kitchen_dashboard, name="kitchen-dashboard"),
    path("orders/stream/", views.order_stream, name="order-stream"),
]
