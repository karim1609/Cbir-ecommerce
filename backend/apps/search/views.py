import logging

from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.image_processing.exceptions import (
    FeatureExtractionError,
    InvalidImageError,
    ModelInitializationError,
)
from apps.search.serializers import (
    ImageSearchRequestSerializer,
    SearchResultSerializer,
)
from apps.search.services import ImageSearchService

logger = logging.getLogger(__name__)


class ImageSearchView(APIView):
    """POST /api/search/image/ - Visual similarity product search using DINOv2."""

    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ImageSearchRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        uploaded_image = serializer.validated_data["image"]
        limit = serializer.validated_data["limit"]
        category_slug = serializer.validated_data.get("category", "").strip()

        try:
            output = ImageSearchService().search(
                uploaded_image,
                limit=limit,
                category_slug=category_slug or None,
            )
        except InvalidImageError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except ModelInitializationError:
            logger.exception("Visual search model initialization failed")
            return Response(
                {"detail": "Visual search model is currently unavailable. Please try again later."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except FeatureExtractionError:
            logger.exception("Visual feature extraction failed during image search")
            return Response(
                {"detail": "Failed to analyze the uploaded image. Please try another image."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        serialized_results = SearchResultSerializer(
            output.hits,
            many=True,
            context={"request": request},
        )
        meta = output.query_metadata
        return Response(
            {
                "model": output.model_id,
                "embedding_dim": output.embedding_dim,
                "search_time": output.search_time,
                "count": len(output.hits),
                "query_image": {
                    "filename": meta.filename,
                    "format": meta.image_format,
                    "width": meta.width,
                    "height": meta.height,
                    "size_bytes": meta.size_bytes,
                },
                "results": serialized_results.data,
            },
            status=status.HTTP_200_OK,
        )
