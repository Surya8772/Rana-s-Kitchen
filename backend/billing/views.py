import json

import requests
from django.conf import settings
from django.core.signing import BadSignature, SignatureExpired
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from orders.models import Order
from staff.models import StaffProfile
from staff.permissions import has_staff_role
from tables.models import TableSession
from tables.sessions import SESSION_COOKIE_NAME, get_open_session

from .models import Bill, BillRequest, Payment, WhatsAppDelivery
from .pdf import render_bill_pdf
from .serializers import (
    BillRequestSerializer,
    BillSerializer,
    PaymentSerializer,
    WhatsAppDeliverySerializer,
)
from .services import (
    create_razorpay_order,
    fetch_razorpay_payment,
    generate_bill_for_session,
    make_bill_token,
    normalize_indian_mobile,
    record_counter_payment,
    settle_bill_payment,
    verify_bill_token,
    verify_razorpay_webhook_signature,
)
from .tasks import enqueue_ebill_delivery
from .whatsapp import verify_whatsapp_webhook_signature


class BillRequestThrottle(AnonRateThrottle):
    """Rate limit customer bill requests per table session."""

    rate = "5/minute"

    def get_cache_key(self, request, view):
        session_id = request.COOKIES.get(SESSION_COOKIE_NAME)
        ident = session_id if session_id else self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


def _no_session():
    return Response(
        {"error": "No open table session. Scan the table QR code again."},
        status=status.HTTP_403_FORBIDDEN,
    )


class BillRequestCreateView(APIView):
    """Customer: request the bill for the current table session."""

    throttle_classes = [BillRequestThrottle]

    def post(self, request):
        session = get_open_session(request)
        if session is None:
            return _no_session()

        existing_bill = (
            Bill.objects.filter(table_session=session)
            .exclude(status=Bill.STATUS_VOID)
            .first()
        )
        if existing_bill is not None:
            return Response(
                {"error": "Bill has already been issued for this table."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        has_items = session.orders.exclude(status=Order.STATUS_CANCELLED).exists()
        if not has_items:
            return Response(
                {"error": "Place an order before requesting the bill."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_number = str(request.data.get("whatsapp_number") or "").strip()
        consent = bool(request.data.get("whatsapp_consent", False))
        normalized_number = ""
        if raw_number:
            if not consent:
                return Response(
                    {"error": "Please confirm 'Send my bill on WhatsApp' to consent."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            try:
                normalized_number = normalize_indian_mobile(raw_number)
            except ValueError as exc:
                return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        elif consent:
            return Response(
                {"error": "Enter your WhatsApp number to receive the e-bill."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        existing_req = BillRequest.objects.filter(
            table_session=session, status=BillRequest.STATUS_OPEN
        ).first()
        if existing_req is not None:
            return Response(
                BillRequestSerializer(existing_req).data, status=status.HTTP_200_OK
            )

        req = BillRequest.objects.create(
            table_session=session,
            whatsapp_number=normalized_number,
            whatsapp_consent=consent,
        )
        session.touch()
        return Response(BillRequestSerializer(req).data, status=status.HTTP_201_CREATED)


class CurrentBillView(APIView):
    """Customer: get current bill request status and issued bill (if any)."""

    def get(self, request):
        session = get_open_session(request)
        if session is None:
            return _no_session()

        bill_req = BillRequest.objects.filter(
            table_session=session, status=BillRequest.STATUS_OPEN
        ).first()
        bill = (
            Bill.objects.filter(table_session=session)
            .exclude(status=Bill.STATUS_VOID)
            .prefetch_related("lines", "payments", "deliveries")
            .first()
        )
        ebill_url = (
            f"/api/v1/bills/public/{make_bill_token(bill.id)}/?download=1"
            if bill
            else None
        )
        return Response(
            {
                "bill_requested": bill_req is not None or bill is not None,
                "bill_request": BillRequestSerializer(bill_req).data if bill_req else None,
                "bill": BillSerializer(bill).data if bill else None,
                "ebill_url": ebill_url,
            }
        )


class CounterGenerateBillView(APIView):
    """Staff-only: generate an immutable Bill for a table session."""

    def post(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER, StaffProfile.ROLE_CASHIER):
            return Response({"error": "Counter or owner access required."}, status=status.HTTP_403_FORBIDDEN)

        session_id = request.data.get("session_id")
        if not session_id:
            return Response(
                {"error": "session_id is required."}, status=status.HTTP_400_BAD_REQUEST
            )

        session = get_object_or_404(TableSession, pk=session_id)
        try:
            bill = generate_bill_for_session(session)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(BillSerializer(bill).data, status=status.HTTP_201_CREATED)


class CounterReopenSessionView(APIView):
    """Staff-only: reopen ordering for a session by cancelling an open BillRequest."""

    def post(self, request, session_id):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER, StaffProfile.ROLE_CASHIER):
            return Response({"error": "Counter or owner access required."}, status=status.HTTP_403_FORBIDDEN)

        session = get_object_or_404(TableSession, pk=session_id)
        has_bill = (
            Bill.objects.filter(table_session=session)
            .exclude(status=Bill.STATUS_VOID)
            .exists()
        )
        if has_bill:
            return Response(
                {"error": "Cannot reopen ordering after a bill has been issued."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        BillRequest.objects.filter(
            table_session=session, status=BillRequest.STATUS_OPEN
        ).update(status=BillRequest.STATUS_CANCELLED, updated_at=timezone.now())
        return Response({"status": "reopened"})


class BillDetailView(APIView):
    """View a single Bill (staff or owning table session)."""

    def get(self, request, pk):
        is_staff = request.user.is_authenticated and request.user.is_staff
        if is_staff:
            bill = get_object_or_404(Bill.objects.prefetch_related("lines"), pk=pk)
            return Response(BillSerializer(bill).data)

        session = get_open_session(request)
        if session is None:
            return _no_session()

        bill = (
            Bill.objects.filter(pk=pk, table_session=session)
            .prefetch_related("lines")
            .first()
        )
        if bill is None:
            return Response({"error": "Bill not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(BillSerializer(bill).data)


class RazorpayOrderCreateView(APIView):
    """Customer: create a Razorpay order for an issued Bill."""

    def post(self, request, pk):
        session = get_open_session(request)
        if session is None:
            return _no_session()

        bill = Bill.objects.filter(pk=pk, table_session=session).first()
        if bill is None:
            return Response({"error": "Bill not found."}, status=status.HTTP_404_NOT_FOUND)

        try:
            payment = create_razorpay_order(bill)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except requests.RequestException:
            return Response(
                {"error": "Unable to reach payment gateway. Please try again or pay at counter."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {
                "key_id": settings.RAZORPAY_KEY_ID,
                "order_id": payment.gateway_order_id,
                "amount_paise": payment.amount_paise,
                "currency": "INR",
                "invoice_number": bill.invoice_number,
            },
            status=status.HTTP_201_CREATED,
        )


@method_decorator(csrf_exempt, name="dispatch")
class RazorpayWebhookView(APIView):
    """Razorpay webhook: marks a Bill paid ONLY after signature + status verification."""

    authentication_classes: list = []
    permission_classes: list = []
    throttle_classes: list = []

    def post(self, request):
        signature = request.headers.get("X-Razorpay-Signature", "")
        raw_body = request.body
        if not verify_razorpay_webhook_signature(
            raw_body, signature, settings.RAZORPAY_WEBHOOK_SECRET
        ):
            return Response({"error": "Invalid signature."}, status=status.HTTP_403_FORBIDDEN)

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return Response({"error": "Invalid JSON."}, status=status.HTTP_400_BAD_REQUEST)

        event = payload.get("event")
        if event not in ("payment.captured", "order.paid"):
            return Response({"status": "ignored"})

        payment_entity = (
            payload.get("payload", {}).get("payment", {}).get("entity", {})
        )
        rzp_order_id = payment_entity.get("order_id") or (
            payload.get("payload", {}).get("order", {}).get("entity", {}).get("id")
        )
        rzp_payment_id = payment_entity.get("id", "")
        amount = payment_entity.get("amount")
        currency = payment_entity.get("currency")

        if not rzp_order_id:
            return Response({"error": "Missing order_id."}, status=status.HTTP_400_BAD_REQUEST)

        payment = (
            Payment.objects.select_related("bill")
            .filter(gateway_order_id=rzp_order_id, method=Payment.METHOD_RAZORPAY)
            .first()
        )
        if payment is None:
            return Response({"error": "Payment order not found."}, status=status.HTTP_404_NOT_FOUND)

        if currency and currency != "INR":
            return Response({"error": "Currency mismatch."}, status=status.HTTP_400_BAD_REQUEST)

        if amount is not None and amount != payment.bill.total_paise:
            return Response({"error": "Amount mismatch."}, status=status.HTTP_400_BAD_REQUEST)

        # Re-fetch payment status from Razorpay API when credentials are configured.
        if rzp_payment_id and settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET:
            try:
                fetched = fetch_razorpay_payment(rzp_payment_id)
            except requests.RequestException:
                return Response(
                    {"error": "Could not verify payment with gateway."},
                    status=status.HTTP_502_BAD_GATEWAY,
                )
            if (
                fetched.get("status") != "captured"
                or fetched.get("amount") != payment.bill.total_paise
                or fetched.get("currency") != "INR"
            ):
                return Response(
                    {"error": "Gateway payment verification failed."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        try:
            settle_bill_payment(
                payment.bill_id,
                payment,
                gateway_payment_id=rzp_payment_id,
                gateway_signature=signature,
            )
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"status": "ok"})


class CounterPayBillView(APIView):
    """Staff-only: mark an issued Bill paid by cash or UPI at the counter."""

    def post(self, request, pk):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER, StaffProfile.ROLE_CASHIER):
            return Response({"error": "Counter or owner access required."}, status=status.HTTP_403_FORBIDDEN)

        bill = get_object_or_404(Bill, pk=pk)
        method = request.data.get("method")
        try:
            settled_bill, payment = record_counter_payment(bill, method, request.user)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "bill": BillSerializer(settled_bill).data,
                "payment": PaymentSerializer(payment).data,
            }
        )


class PublicBillView(APIView):
    """Signed, expiring public link to view or download a Bill PDF."""

    authentication_classes: list = []
    permission_classes: list = []

    def get(self, request, token):
        try:
            bill_id = verify_bill_token(token)
        except SignatureExpired:
            return Response(
                {"error": "This e-bill link has expired."},
                status=status.HTTP_410_GONE,
            )
        except BadSignature:
            return Response(
                {"error": "Invalid e-bill link."},
                status=status.HTTP_404_NOT_FOUND,
            )

        bill = get_object_or_404(
            Bill.objects.select_related("table_session__table").prefetch_related("lines"),
            pk=bill_id,
        )
        if (
            request.query_params.get("download") == "1"
            or request.query_params.get("format") == "pdf"
        ):
            pdf_bytes = render_bill_pdf(bill)
            resp = HttpResponse(pdf_bytes, content_type="application/pdf")
            resp["Content-Disposition"] = (
                f'attachment; filename="{bill.invoice_number}.pdf"'
            )
            return resp
        return Response(BillSerializer(bill).data)


class CounterResendWhatsAppView(APIView):
    """Staff-only: correct WhatsApp number or resend e-bill for a Bill."""

    def post(self, request, pk):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER, StaffProfile.ROLE_CASHIER):
            return Response({"error": "Counter or owner access required."}, status=status.HTTP_403_FORBIDDEN)

        bill = get_object_or_404(Bill, pk=pk)
        if bill.whatsapp_opt_out:
            return Response(
                {"error": "Customer has opted out of WhatsApp messages."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_number = str(request.data.get("whatsapp_number") or "").strip()
        if raw_number:
            try:
                bill.whatsapp_number = normalize_indian_mobile(raw_number)
            except ValueError as exc:
                return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
            bill.whatsapp_consent = True
            bill.save(update_fields=["whatsapp_number", "whatsapp_consent"])

        if not bill.whatsapp_number or not bill.whatsapp_consent:
            return Response(
                {"error": "No consented WhatsApp number on this bill."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        delivery = enqueue_ebill_delivery(bill)
        return Response(
            WhatsAppDeliverySerializer(delivery).data,
            status=status.HTTP_202_ACCEPTED,
        )


class WhatsAppOptOutView(APIView):
    """Allow a customer to opt out of WhatsApp e-bill messages."""

    authentication_classes: list = []
    permission_classes: list = []

    def post(self, request):
        token = str(request.data.get("token") or "").strip()
        if token:
            try:
                bill_id = verify_bill_token(token)
            except (SignatureExpired, BadSignature):
                return Response(
                    {"error": "Invalid or expired link."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            bill = get_object_or_404(Bill, pk=bill_id)
        else:
            session = get_open_session(request)
            if session is None:
                return _no_session()
            bill = Bill.objects.filter(table_session=session).first()
            if bill is None:
                return Response(
                    {"error": "No bill found."}, status=status.HTTP_404_NOT_FOUND
                )

        bill.whatsapp_opt_out = True
        bill.save(update_fields=["whatsapp_opt_out"])
        bill.deliveries.filter(status=WhatsAppDelivery.STATUS_QUEUED).update(
            status=WhatsAppDelivery.STATUS_OPTED_OUT
        )
        return Response({"status": "opted_out"})


@method_decorator(csrf_exempt, name="dispatch")
class WhatsAppWebhookView(APIView):
    """Meta WhatsApp Cloud API webhook for delivery status & opt-out replies."""

    authentication_classes: list = []
    permission_classes: list = []
    throttle_classes: list = []

    def get(self, request):
        mode = request.query_params.get("hub.mode")
        token = request.query_params.get("hub.verify_token")
        challenge = request.query_params.get("hub.challenge", "")
        if (
            mode == "subscribe"
            and settings.WHATSAPP_VERIFY_TOKEN
            and token == settings.WHATSAPP_VERIFY_TOKEN
        ):
            return HttpResponse(challenge, content_type="text/plain")
        return Response({"error": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)

    def post(self, request):
        sig = request.headers.get("X-Hub-Signature-256", "")
        if not verify_whatsapp_webhook_signature(
            request.body, sig, settings.WHATSAPP_APP_SECRET
        ):
            return Response({"error": "Invalid signature."}, status=status.HTTP_403_FORBIDDEN)

        try:
            payload = json.loads(request.body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return Response({"error": "Invalid JSON."}, status=status.HTTP_400_BAD_REQUEST)

        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                for st in value.get("statuses", []):
                    msg_id = st.get("id")
                    new_status = st.get("status")
                    if msg_id and new_status in (
                        WhatsAppDelivery.STATUS_SENT,
                        WhatsAppDelivery.STATUS_DELIVERED,
                        WhatsAppDelivery.STATUS_READ,
                        WhatsAppDelivery.STATUS_FAILED,
                    ):
                        WhatsAppDelivery.objects.filter(
                            provider_message_id=msg_id
                        ).update(status=new_status)

                for msg in value.get("messages", []):
                    text_body = (
                        msg.get("text", {}).get("body", "").strip().upper()
                    )
                    sender = msg.get("from", "")
                    if text_body in ("STOP", "UNSUBSCRIBE") and sender:
                        normalized = f"+{sender.lstrip('+')}"
                        Bill.objects.filter(whatsapp_number=normalized).update(
                            whatsapp_opt_out=True
                        )

        return Response({"status": "ok"})
