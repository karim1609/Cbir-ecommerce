import time

from django.core.management.base import BaseCommand

from apps.image_processing.services.feature_extractor import get_extractor
from apps.image_processing.services.indexing import index_product_images_batch
from apps.products.models import ProductImage


class Command(BaseCommand):
    help = "Extract and persist 384-D DINOv2 ViT-S/14 embeddings for catalogue ProductImage records."

    def add_arguments(self, parser):
        parser.add_argument(
            "--rebuild",
            action="store_true",
            help="Re-extract embeddings for all images, even if already indexed.",
        )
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
            help="Optionally limit the number of product images processed.",
        )
        parser.add_argument(
            "--product-id",
            type=int,
            default=None,
            help="Index images belonging to a single product ID.",
        )

    def handle(self, *args, **options):
        rebuild = options["rebuild"]
        batch_size = max(1, options["batch_size"])
        limit = options["limit"]
        product_id = options["product_id"]

        self.stdout.write(self.style.MIGRATE_HEADING("=== DINOv2 Catalog Image Indexer ==="))

        queryset = ProductImage.objects.select_related("product").order_by("id")
        if product_id is not None:
            queryset = queryset.filter(product_id=product_id)

        if not rebuild:
            queryset = queryset.filter(feature__isnull=True) | ProductImage.objects.select_related("product").filter(
                feature__isnull=False
            )
            # Keep ordering after union/OR; index_product_images_batch checks checksum/model too.
            queryset = queryset.order_by("id")

        if limit is not None and limit > 0:
            queryset = queryset[:limit]

        images = list(queryset)
        if not images:
            self.stdout.write(self.style.WARNING("No product images found to index."))
            return

        extractor = get_extractor()
        self.stdout.write(
            f"Model: {extractor.model_id} | Device: {extractor.device} | "
            f"Images: {len(images)} | Batch size: {batch_size} | Rebuild: {rebuild}"
        )

        started_at = time.monotonic()

        def report_progress(processed: int, total_pending: int, summary):
            self.stdout.write(
                f"Progress: {processed}/{total_pending} processed "
                f"(indexed={summary.indexed}, failed={summary.failed})"
            )

        summary = index_product_images_batch(
            images,
            extractor=extractor,
            rebuild=rebuild,
            batch_size=batch_size,
            progress_callback=report_progress,
        )
        elapsed = time.monotonic() - started_at

        self.stdout.write("\n" + self.style.MIGRATE_HEADING("=== Indexing Summary ==="))
        self.stdout.write(f"Total inspected : {summary.total}")
        self.stdout.write(f"Indexed         : {summary.indexed}")
        self.stdout.write(f"Skipped         : {summary.skipped}")
        self.stdout.write(f"Failed          : {summary.failed}")
        self.stdout.write(f"Duration        : {elapsed:.2f}s")

        if summary.errors:
            self.stderr.write(self.style.WARNING("Errors encountered:"))
            for img_id, msg in summary.errors:
                self.stderr.write(self.style.ERROR(f"  - ProductImage #{img_id}: {msg}"))
        else:
            self.stdout.write(self.style.SUCCESS("Catalog indexing completed cleanly."))
