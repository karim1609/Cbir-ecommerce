from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Rebuild all DINOv2 catalogue image embeddings in PostgreSQL."

    def add_arguments(self, parser):
        parser.add_argument(
            "--batch-size",
            type=int,
            default=16,
            help="Number of images per inference batch (default: 16).",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=None,
            help="Optionally limit the number of product images rebuilt.",
        )

    def handle(self, *args, **options):
        call_command(
            "index_product_images",
            rebuild=True,
            batch_size=options["batch_size"],
            limit=options["limit"],
            stdout=self.stdout,
            stderr=self.stderr,
        )
