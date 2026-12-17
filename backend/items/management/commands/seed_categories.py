"""Management command to populate default campus item categories."""
from django.core.management.base import BaseCommand

from items.models import Category

DEFAULT_CATEGORIES = [
    ("Electronics", "Phones, laptops, chargers, earphones, calculators, USB drives"),
    ("ID Cards & Documents", "College ID cards, library cards, admit cards, notebooks"),
    ("Books & Stationery", "Textbooks, lab manuals, pens, pencil cases"),
    ("Bags & Wallets", "Backpacks, handbags, wallets, purses"),
    ("Keys", "Hostel keys, locker keys, bike or car keys"),
    ("Accessories", "Watches, glasses, umbrellas, jewelry"),
    ("Bottles & Lunchboxes", "Water bottles, flasks, tiffin boxes"),
    ("Other", "Any other campus belongings"),
]


class Command(BaseCommand):
    """Create initial campus item categories idempotently."""

    help = "Seed default CampusFind item categories."

    def handle(self, *args: object, **options: object) -> None:
        created_count = 0
        for name, description in DEFAULT_CATEGORIES:
            _, created = Category.objects.get_or_create(
                name=name,
                defaults={"description": description},
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Category seeding complete. Created {created_count} new categories "
                f"(total: {Category.objects.count()})."
            )
        )
