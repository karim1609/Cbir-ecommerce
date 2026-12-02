from rest_framework import serializers

from apps.image_processing.services.preprocessing import (
    ALLOWED_IMAGE_FORMATS,
    DEFAULT_MAX_UPLOAD_MB,
)
from apps.image_processing.services.retrieval import TOP_K
from apps.products.serializers import ProductSerializer


class ImageSearchRequestSerializer(serializers.Serializer):
    image = serializers.ImageField()
    limit = serializers.IntegerField(
        required=False,
        default=TOP_K,
        min_value=1,
        max_value=50,
    )
    category = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )

    def validate_image(self, file):
        max_bytes = DEFAULT_MAX_UPLOAD_MB * 1024 * 1024
        if file.size == 0:
            raise serializers.ValidationError("Uploaded image file is empty.")
        if file.size > max_bytes:
            raise serializers.ValidationError(
                f"Image too large (max {DEFAULT_MAX_UPLOAD_MB} MB)."
            )
        image_format = getattr(getattr(file, "image", None), "format", None)
        if image_format and image_format.upper() not in ALLOWED_IMAGE_FORMATS:
            raise serializers.ValidationError(
                "Unsupported format. Use JPEG, PNG, or WebP."
            )
        return file


class SearchResultSerializer(serializers.Serializer):
    rank = serializers.IntegerField()
    product_id = serializers.IntegerField(source="product.id")
    name = serializers.CharField(source="product.name")
    slug = serializers.CharField(source="product.slug")
    price = serializers.DecimalField(
        source="product.price",
        max_digits=10,
        decimal_places=2,
    )
    image = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    similarity = serializers.SerializerMethodField()
    similarity_score = serializers.SerializerMethodField()
    product = serializers.SerializerMethodField()

    def get_image(self, hit) -> str:
        return self.get_image_url(hit)

    def get_image_url(self, hit) -> str:
        request = self.context.get("request")
        url = hit.matched_image.image.url
        return request.build_absolute_uri(url) if request else url

    def get_similarity(self, hit) -> float:
        return round(float(hit.similarity), 4)

    def get_similarity_score(self, hit) -> float:
        return round(float(hit.similarity), 4)

    def get_product(self, hit) -> dict:
        return ProductSerializer(hit.product, context=self.context).data
