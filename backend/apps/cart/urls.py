from django.urls import path

from apps.cart.views import (
    CartItemCreateView,
    CartItemDetailView,
    CartMergeView,
    CartView,
)

app_name = "cart"

urlpatterns = [
    path("", CartView.as_view(), name="cart-detail"),
    path("items/", CartItemCreateView.as_view(), name="cart-item-add"),
    path("items/<int:product_id>/", CartItemDetailView.as_view(), name="cart-item-detail"),
    path("merge/", CartMergeView.as_view(), name="cart-merge"),
]
