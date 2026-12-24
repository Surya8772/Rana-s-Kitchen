from io import BytesIO

from django.utils import timezone
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from .models import Bill


def _fmt_rs(paise: int) -> str:
    sign = "-" if paise < 0 else ""
    rupees = abs(paise) / 100
    return f"{sign}Rs. {rupees:,.2f}"


def render_bill_pdf(bill: Bill) -> bytes:
    """Render an immutable Bill as a clean A4 PDF invoice."""
    buf = BytesIO()
    p = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    y = height - 20 * mm
    left = 20 * mm
    right = width - 20 * mm

    # Header
    p.setFont("Helvetica-Bold", 16)
    p.drawString(left, y, bill.restaurant_name)
    y -= 6 * mm

    p.setFont("Helvetica", 10)
    p.drawString(left, y, bill.restaurant_address)
    y -= 5 * mm

    phone_str = bill.restaurant_phone or "Not set"
    email_str = bill.restaurant_email or "Not set"
    p.drawString(left, y, f"Phone: {phone_str}  |  Email: {email_str}")
    y -= 5 * mm

    if bill.gst_number or bill.fssai_number:
        parts = []
        if bill.gst_number:
            parts.append(f"GSTIN: {bill.gst_number}")
        if bill.fssai_number:
            parts.append(f"FSSAI: {bill.fssai_number}")
        p.drawString(left, y, "  |  ".join(parts))
        y -= 5 * mm

    y -= 3 * mm
    p.line(left, y, right, y)
    y -= 7 * mm

    # Invoice metadata
    created_ist = timezone.localtime(bill.created_at)
    p.setFont("Helvetica-Bold", 11)
    p.drawString(left, y, f"Invoice: {bill.invoice_number}")
    p.drawRightString(right, y, f"Status: {bill.status.upper()}")
    y -= 5 * mm
    p.setFont("Helvetica", 10)
    p.drawString(left, y, f"Table {bill.table_session.table.number}")
    p.drawRightString(right, y, created_ist.strftime("%d %b %Y, %I:%M %p IST"))
    y -= 7 * mm

    # Line items header
    p.line(left, y, right, y)
    y -= 5 * mm
    p.setFont("Helvetica-Bold", 10)
    p.drawString(left, y, "Item")
    p.drawRightString(right - 55 * mm, y, "Qty")
    p.drawRightString(right - 25 * mm, y, "Rate")
    p.drawRightString(right, y, "Amount")
    y -= 3 * mm
    p.line(left, y, right, y)
    y -= 5 * mm

    p.setFont("Helvetica", 10)
    for line in bill.lines.all():
        if y < 35 * mm:
            p.showPage()
            y = height - 20 * mm
            p.setFont("Helvetica", 10)
        p.drawString(left, y, line.name[:42])
        p.drawRightString(right - 55 * mm, y, str(line.quantity))
        p.drawRightString(right - 25 * mm, y, _fmt_rs(line.unit_price_paise))
        p.drawRightString(right, y, _fmt_rs(line.line_total_paise))
        y -= 5 * mm

    y -= 2 * mm
    p.line(left, y, right, y)
    y -= 6 * mm

    # Totals
    def _row(label: str, amount: int, bold: bool = False):
        nonlocal y
        p.setFont("Helvetica-Bold" if bold else "Helvetica", 10 if not bold else 12)
        p.drawRightString(right - 35 * mm, y, label)
        p.drawRightString(right, y, _fmt_rs(amount))
        y -= 5.5 * mm

    _row("Subtotal:", bill.subtotal_paise)
    if bill.discount_paise > 0:
        _row("Discount:", -bill.discount_paise)
    if bill.cgst_paise > 0 or bill.sgst_paise > 0:
        half_rate = bill.tax_rate_percent / 2
        _row(f"CGST ({half_rate:.2f}%):", bill.cgst_paise)
        _row(f"SGST ({half_rate:.2f}%):", bill.sgst_paise)
    if bill.round_off_paise != 0:
        _row("Round-off:", bill.round_off_paise)
    _row("Total:", bill.total_paise, bold=True)

    y -= 8 * mm
    p.setFont("Helvetica", 9)
    p.drawCentredString(width / 2, y, "Thank you for dining with us.")

    p.showPage()
    p.save()
    return buf.getvalue()
