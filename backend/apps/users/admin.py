from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User, UserAddress, UserSession


class UserAddressInline(admin.TabularInline):
    model = UserAddress
    extra = 0


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("email", "username", "first_name", "last_name", "phone", "is_staff")
    fieldsets = UserAdmin.fieldsets + (
        ("Extra info", {"fields": ("phone",)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Extra info", {"fields": ("email", "phone")}),
    )
    inlines = [UserAddressInline]


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "ip_address", "is_active", "created_at", "last_activity_at", "expires_at")
    list_filter = ("is_active",)
    search_fields = ("user__email", "user__username", "refresh_jti", "ip_address")
    readonly_fields = ("id", "refresh_jti", "created_at", "last_activity_at", "revoked_at")
