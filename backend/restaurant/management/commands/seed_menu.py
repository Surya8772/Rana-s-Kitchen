from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from menu.models import Category, MenuItem

# (category, [(name, price_rupees, description, spice_level, is_jain_friendly), ...])
# NOTE: All items start as NOT Jain-friendly. Jain-friendly means no onion,
# no garlic, no root vegetables (potato, carrot, radish, ...). The restaurant
# should confirm which dishes qualify and flip the flag here; no dish is
# claimed Jain-friendly without confirmation.
MENU = [
    (
        "North Indian",
        [
            ("Dal Tadka", 130, "Yellow lentils tempered with cumin and ghee", 1, False),
            ("Dal Makhani", 170, "Black lentils and kidney beans slow-cooked with butter and cream", 1, False),
            ("Paneer Butter Masala", 220, "Paneer cubes in a rich tomato and butter gravy", 1, False),
            ("Kadai Paneer", 220, "Paneer and bell peppers cooked in a spiced kadai masala", 2, False),
            ("Shahi Paneer", 230, "Paneer in a creamy cashew and onion gravy", 1, False),
            ("Palak Paneer", 210, "Paneer simmered in a spiced spinach puree", 1, False),
            ("Matar Paneer", 200, "Paneer and green peas in a tomato-onion gravy", 1, False),
            ("Malai Kofta", 230, "Vegetable and paneer dumplings in a creamy gravy", 1, False),
            ("Veg Kolhapuri", 190, "Mixed vegetables in a spicy Maharashtrian gravy", 3, False),
            ("Mix Veg", 160, "Seasonal vegetables cooked together in a light gravy", 1, False),
            ("Aloo Gobi", 150, "Potatoes and cauliflower tossed with spices", 1, False),
            ("Chana Masala", 150, "Chickpeas in a spiced onion-tomato gravy", 2, False),
            ("Rajma Masala", 150, "Kidney beans in a thick tomato gravy", 1, False),
            ("Paneer Tikka", 240, "Paneer and vegetables marinated and grilled", 2, False),
            ("Litti Chokha", 120, "Wheat dumplings served with mashed roasted vegetables", 2, False),
            ("Jeera Rice", 110, "Basmati rice tempered with cumin", 0, False),
            ("Veg Pulao", 140, "Basmati rice cooked with mixed vegetables and mild spices", 1, False),
            ("Veg Biryani", 180, "Layered basmati rice with vegetables and aromatic spices", 2, False),
            ("Butter Naan", 40, "Leavened flatbread baked with butter", 0, False),
            ("Tandoori Roti", 20, "Whole wheat flatbread baked in the tandoor", 0, False),
            ("Laccha Paratha", 50, "Flaky layered whole wheat flatbread", 0, False),
        ],
    ),
    (
        "South Indian",
        [
            ("Plain Dosa", 80, "Rice and lentil crepe served with sambar and chutney", 1, False),
            ("Masala Dosa", 110, "Dosa stuffed with spiced potato filling", 1, False),
            ("Mysore Masala Dosa", 130, "Dosa with a spicy red chutney and potato filling", 2, False),
            ("Rava Dosa", 110, "Crispy semolina crepe served with sambar and chutney", 1, False),
            ("Paneer Dosa", 140, "Dosa stuffed with spiced paneer", 1, False),
            ("Set Dosa", 100, "Soft, spongy dosas served in a set of three", 1, False),
            ("Idli Sambar (2 pcs)", 70, "Steamed rice cakes served with lentil stew", 0, False),
            ("Medu Vada (2 pcs)", 80, "Crispy lentil doughnuts served with sambar and chutney", 1, False),
            ("Onion Uttapam", 110, "Thick rice-lentil pancake topped with onions", 1, False),
            ("Mixed Veg Uttapam", 120, "Thick rice-lentil pancake topped with mixed vegetables", 1, False),
            ("Curd Rice", 90, "Rice mixed with yogurt and tempered with curry leaves", 0, False),
            ("Lemon Rice", 90, "Rice tempered with lemon, peanuts and curry leaves", 1, False),
            ("Veg Upma", 70, "Semolina cooked with vegetables and tempering spices", 1, False),
            ("Pongal", 90, "Rice and lentils cooked with pepper and ghee", 0, False),
        ],
    ),
    (
        "Chinese",
        [
            ("Veg Manchurian Dry", 150, "Vegetable dumplings tossed in a spiced soy-garlic sauce", 2, False),
            ("Veg Manchurian Gravy", 160, "Vegetable dumplings in a savory soy-based gravy", 2, False),
            ("Veg Hakka Noodles", 130, "Noodles stir-fried with vegetables and soy sauce", 1, False),
            ("Schezwan Noodles", 140, "Noodles stir-fried with a spicy Schezwan sauce", 3, False),
            ("Veg Fried Rice", 130, "Rice stir-fried with vegetables and soy sauce", 1, False),
            ("Schezwan Fried Rice", 140, "Rice stir-fried with a spicy Schezwan sauce", 3, False),
            ("Paneer Chilli Dry", 210, "Paneer tossed with peppers in a spicy chilli sauce", 3, False),
            ("Chilli Potato", 140, "Fried potatoes tossed in a sweet and spicy chilli sauce", 2, False),
            ("Crispy Corn", 160, "Corn kernels fried and tossed in a spiced batter", 1, False),
            ("Veg Spring Roll", 120, "Vegetables rolled in a pastry and fried until crisp", 1, False),
            ("Veg Momos Steamed (6 pcs)", 90, "Steamed vegetable dumplings served with a spicy dip", 1, False),
            ("Veg Momos Fried (6 pcs)", 100, "Fried vegetable dumplings served with a spicy dip", 1, False),
            ("Hot and Sour Soup", 90, "A spicy and tangy vegetable soup", 2, False),
            ("Sweet Corn Soup", 90, "A creamy corn and vegetable soup", 0, False),
        ],
    ),
    (
        "Drinks",
        [
            ("Masala Chai", 20, "Spiced tea brewed with milk", 0, False),
            ("Filter Coffee", 40, "South Indian filter coffee with milk", 0, False),
            ("Cold Coffee", 90, "Chilled coffee with milk and ice cream", 0, False),
            ("Fresh Lime Soda", 60, "Lime juice with soda, sweet or salted", 0, False),
            ("Sweet Lassi", 70, "Churned yogurt with sugar", 0, False),
            ("Salted Lassi", 60, "Churned yogurt with salt and roasted cumin", 0, False),
            ("Mango Shake", 100, "Mango blended with milk and ice cream", 0, False),
            ("Chocolate Shake", 110, "Chocolate blended with milk and ice cream", 0, False),
            ("Virgin Mojito", 90, "Mint, lime and soda served over ice", 0, False),
            ("Jaljeera", 50, "Tangy cumin and mint drink", 1, False),
            ("Chaas", 40, "Spiced buttermilk", 0, False),
            ("Soft Drink", 40, "Bottled carbonated beverage", 0, False),
            ("Packaged Water", 20, "Sealed drinking water", 0, False),
        ],
    ),
]


class Command(BaseCommand):
    help = "Seed the pure veg menu. Re-running never duplicates items."

    def handle(self, *args, **options):
        with transaction.atomic():
            for category_name, items in MENU:
                category, _ = Category.objects.get_or_create(
                    slug=slugify(category_name),
                    defaults={"name": category_name, "sort_order": 0},
                )
                if category.name != category_name:
                    category.name = category_name
                    category.save(update_fields=["name"])
                for index, (name, price, description, spice, jain) in enumerate(items):
                    MenuItem.objects.update_or_create(
                        category=category,
                        slug=slugify(name),
                        defaults={
                            "name": name,
                            "description": description,
                            "price_paise": price * 100,
                            "is_available": True,
                            "spice_level": spice,
                            "is_jain_friendly": jain,
                            "sort_order": index,
                            "image_is_placeholder": True,
                        },
                    )
        total = MenuItem.objects.count()
        self.stdout.write(self.style.SUCCESS(f"Seeded {total} menu items."))
