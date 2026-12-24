from django.urls import path

from . import views

urlpatterns = [
    path("bills/request/", views.BillRequestCreateView.as_view(), name="bill-request"),
    path("bills/current/", views.CurrentBillView.as_view(), name="bill-current"),
    path("bills/opt-out/", views.WhatsAppOptOutView.as_view(), name="bill-whatsapp-optout"),
    path(
        "bills/public/<str:token>/",
        views.PublicBillView.as_view(),
        name="bill-public",
    ),
    path("bills/<int:pk>/", views.BillDetailView.as_view(), name="bill-detail"),
    path(
        "bills/<int:pk>/pay/razorpay/",
        views.RazorpayOrderCreateView.as_view(),
        name="bill-pay-razorpay",
    ),
    path(
        "payments/razorpay/webhook/",
        views.RazorpayWebhookView.as_view(),
        name="razorpay-webhook",
    ),
    path(
        "webhooks/whatsapp/",
        views.WhatsAppWebhookView.as_view(),
        name="whatsapp-webhook",
    ),
    path(
        "counter/bills/generate/",
        views.CounterGenerateBillView.as_view(),
        name="counter-bill-generate",
    ),
    path(
        "counter/bills/<int:pk>/pay/",
        views.CounterPayBillView.as_view(),
        name="counter-bill-pay",
    ),
    path(
        "counter/bills/<int:pk>/resend-whatsapp/",
        views.CounterResendWhatsAppView.as_view(),
        name="counter-bill-resend-whatsapp",
    ),
    path(
        "counter/sessions/<int:session_id>/reopen/",
        views.CounterReopenSessionView.as_view(),
        name="counter-session-reopen",
    ),
]
