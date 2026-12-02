from django.db import migrations, models
import django.db.models.deletion
import pgvector.django


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("products", "0002_product_external_id"),
    ]

    operations = [
        pgvector.django.VectorExtension(),
        migrations.CreateModel(
            name="ImageFeature",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("embedding", pgvector.django.VectorField(dimensions=384)),
                (
                    "model_id",
                    models.CharField(
                        db_index=True,
                        default="facebook/dinov2-small",
                        max_length=128,
                    ),
                ),
                ("embedding_dim", models.PositiveSmallIntegerField(default=384)),
                (
                    "preprocessing_version",
                    models.CharField(
                        default="dinov2-auto-processor-v1",
                        max_length=64,
                    ),
                ),
                (
                    "image_checksum",
                    models.CharField(blank=True, db_index=True, max_length=64),
                ),
                ("extracted_at", models.DateTimeField(auto_now=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "product_image",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="feature",
                        to="products.productimage",
                    ),
                ),
            ],
            options={
                "ordering": ["-extracted_at"],
                "indexes": [
                    models.Index(
                        fields=["model_id", "embedding_dim"],
                        name="image_proce_model_i_34a237_idx",
                    ),
                ],
            },
        ),
    ]
