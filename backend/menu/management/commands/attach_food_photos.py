from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from menu.models import MenuItem


class Command(BaseCommand):
    help = "Attach existing photos in MEDIA_ROOT/food/ to matching MenuItem records."

    def handle(self, *args, **options):
        food_dir = Path(settings.MEDIA_ROOT) / "food"
        if not food_dir.exists():
            self.stderr.write(f"Directory not found: {food_dir}")
            return

        files = [
            f
            for f in food_dir.iterdir()
            if f.is_file() and f.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
        ]
        by_stem = {f.stem.lower(): f.name for f in files}

        matched = 0
        unmatched = []
        for item in MenuItem.objects.all():
            slug = item.slug.lower()
            filename = by_stem.get(slug)
            if filename is None:
                # Match stems like 'idli-sambar' -> 'idli-sambar-2-pcs'
                for stem, fname in by_stem.items():
                    if slug.startswith(f"{stem}-"):
                        filename = fname
                        break

            if filename:
                item.image = f"food/{filename}"
                item.image_is_placeholder = False
                item.save(update_fields=["image", "image_is_placeholder", "updated_at"])
                matched += 1
            else:
                unmatched.append(item.name)

        self.stdout.write(f"Attached photos to {matched} menu item(s).")
        if unmatched:
            self.stdout.write(f"Unmatched ({len(unmatched)}): {', '.join(unmatched)}")
