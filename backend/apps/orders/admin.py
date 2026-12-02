from django.contrib import admin

from .models import Order, OrderItem, Payment


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    readonly_fields = ("id", "transaction_id", "provider", "status", "amount", "card_brand", "card_last4", "paid_at")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "user", "status", "total", "created_at")
    list_filter = ("status",)
    search_fields = ("order_number", "user__email", "user__username", "shipping_full_name")
    readonly_fields = ("order_number",)
    inlines = [OrderItemInline, PaymentInline]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("transaction_id", "order", "payment_method", "provider", "amount", "status", "created_at")
    list_filter = ("payment_method", "provider", "status")
    search_fields = ("transaction_id", "order__order_number", "user__email")
    readonly_fields = ("id", "transaction_id", "created_at", "updated_at", "paid_at")
