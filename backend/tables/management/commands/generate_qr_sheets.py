import os

import qrcode
from django.conf import settings
from django.core.management.base import BaseCommand
from reportlab.lib.pagesizes import A6
from reportlab.pdfgen import canvas

from tables.models import Table


OUTPUT_DIR = os.path.join(settings.BASE_DIR, "qr_sheets")


class Command(BaseCommand):
    help = "Generate a printable QR sheet PDF (A6 table-tent layout, one page per table)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            default=OUTPUT_DIR,
            help="Directory to write the PDF files into.",
        )

    def handle(self, *args, **options):
        output_dir = options["output"]
        os.makedirs(output_dir, exist_ok=True)

        restaurant_name = getattr(settings, "SITE_NAME", "RANA's Kitchen")

        tables = Table.objects.filter(active=True).order_by("number")
        if not tables:
            self.stdout.write(self.style.WARNING("No active tables found."))
            return

        created = 0
        for table in tables:
            qr_url = f"{settings.SITE_URL}/t/{table.qr_token}"
            self.stdout.write(f"Table {table.number}: {qr_url}")
            pdf_path = os.path.join(output_dir, f"table_{table.number}_qr.pdf")

            c = canvas.Canvas(pdf_path, pagesize=A6)
            width, height = A6  # 105 x 148 mm

            # QR code
            qr = qrcode.make(qr_url)
            qr_path = os.path.join(output_dir, f"table_{table.number}_qr.png")
            qr.save(qr_path)
            qr_size = min(width, height) * 0.55
            c.drawImage(
                qr_path,
                (width - qr_size) / 2,
                height * 0.45,
                width=qr_size,
                height=qr_size,
            )

            # Restaurant name
            c.setFont("Helvetica-Bold", 16)
            c.drawCentredString(width / 2, height - 40, restaurant_name)

            # Table number (large)
            c.setFont("Helvetica-Bold", 32)
            c.drawCentredString(width / 2, height * 0.38, f"Table {table.number}")

            # Instruction line
            c.setFont("Helvetica", 10)
            c.drawCentredString(width / 2, height * 0.30, "Scan to order")

            c.showPage()
            c.save()

            os.remove(qr_path)
            created += 1

        self.stdout.write(
            self.style.SUCCESS(f"Generated {created} QR sheet PDF(s) in {output_dir}.")
        )
