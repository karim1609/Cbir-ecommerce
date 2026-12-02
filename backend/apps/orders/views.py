from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.orders.models import Order
from apps.orders.serializers import CheckoutSerializer, OrderSerializer
from apps.orders.services import CheckoutError, cancel_user_order, execute_checkout


class OrderListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = (
            Order.objects.filter(user=request.user)
            .prefetch_related("items__product__category", "items__product__images", "payments")
            .order_by("-created_at")
        )
        serializer = OrderSerializer(orders, many=True, context={"request": request})
        return Response({"results": serializer.data}, status=status.HTTP_200_OK)


class OrderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, order_number: str):
        order = get_object_or_404(
            Order.objects.prefetch_related("items__product__category", "items__product__images", "payments"),
            user=request.user,
            order_number=order_number,
        )
        return Response(
            OrderSerializer(order, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )


class CheckoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order, _ = execute_checkout(request.user, serializer.validated_data, request.data)
        except CheckoutError as exc:
            return Response({"detail": str(exc)}, status=exc.status_code)

        order = (
            Order.objects.prefetch_related("items__product__category", "items__product__images", "payments")
            .get(pk=order.pk)
        )
        return Response(
            OrderSerializer(order, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class OrderCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, order_number: str):
        try:
            order = cancel_user_order(request.user, order_number)
        except CheckoutError as exc:
            return Response({"detail": str(exc)}, status=exc.status_code)

        order = (
            Order.objects.prefetch_related("items__product__category", "items__product__images", "payments")
            .get(pk=order.pk)
        )
        return Response(
            OrderSerializer(order, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )
