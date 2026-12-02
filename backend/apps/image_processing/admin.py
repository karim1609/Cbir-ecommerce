from django.contrib import admin

from apps.image_processing.models import ImageFeature


@admin.register(ImageFeature)
class ImageFeatureAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "product_image",
        "model_id",
        "embedding_dim",
        "preprocessing_version",
        "extracted_at",
    )
    list_filter = ("model_id", "embedding_dim", "preprocessing_version")
    search_fields = ("product_image__product__name", "image_checksum")
    readonly_fields = ("created_at", "extracted_at", "image_checksum")
