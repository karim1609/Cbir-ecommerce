from django.apps import AppConfig


class ImageProcessingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.image_processing"
    verbose_name = "Image Processing & CBIR"

    def ready(self) -> None:
        from apps.image_processing import signals  # noqa: F401
