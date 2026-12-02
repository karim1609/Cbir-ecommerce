from django.core.exceptions import ValidationError
from django.db import models, transaction
import uuid
from pathlib import Path


class Product(models.Model):
    external_id = models.PositiveIntegerField(unique=True, null=True, blank=True)
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    brand = models.CharField(max_length=100, blank=True)
    stock = models.PositiveIntegerField(default=0)
    category = models.ForeignKey(
        "categories.Category",
        on_delete=models.PROTECT,
        related_name="products",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__gte=0),
                name="product_price_gte_0",
            ),
        ]
        indexes = [
            models.Index(fields=["is_active", "-created_at"]),
        ]

    def __str__(self):
        return self.name


def product_image_path(instance, filename):
    ext = Path(filename).suffix.lower()
    return f"products/{instance.product_id}/{uuid.uuid4().hex}{ext}"


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
    )
    image = models.ImageField(upload_to=product_image_path)
    alt_text = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)
    position = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["position", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["product"],
                condition=models.Q(is_primary=True),
                name="one_primary_image_per_product",
            ),
        ]

    def clean(self):
        super().clean()
        if self.image and getattr(self.image, "_file", None) is not None:
            from apps.image_processing.exceptions import InvalidImageError
            from apps.image_processing.services.preprocessing import ImagePreprocessor

            try:
                ImagePreprocessor().validate_and_load(
                    self.image,
                    enforce_size_limit=True,
                    enforce_format=True,
                )
            except InvalidImageError as exc:
                raise ValidationError({"image": str(exc)}) from exc

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if self.is_primary:
                ProductImage.objects.filter(
                    product=self.product, is_primary=True
                ).exclude(pk=self.pk).update(is_primary=False)
            super().save(*args, **kwargs)

    def __str__(self):
        return f"Image {self.pk} of {self.product}"