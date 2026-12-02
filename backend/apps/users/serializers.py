import re
import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.users.models import UserAddress, UserSession

User = get_user_model()


class UserAddressSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name")
    postalCode = serializers.CharField(source="postal_code")

    class Meta:
        model = UserAddress
        fields = ["fullName", "phone", "street", "city", "state", "postalCode", "country"]


class UserSerializer(serializers.ModelSerializer):
    firstName = serializers.CharField(source="first_name")
    lastName = serializers.CharField(source="last_name")
    address = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source="date_joined", format="%Y-%m-%dT%H:%M:%SZ", read_only=True)

    class Meta:
        model = User
        fields = ["id", "firstName", "lastName", "email", "phone", "address", "createdAt"]
        read_only_fields = ["id", "email", "createdAt"]

    def get_address(self, obj):
        addr = obj.default_address
        if not addr:
            return None
        return UserAddressSerializer(addr).data


class RegisterSerializer(serializers.Serializer):
    firstName = serializers.CharField(max_length=150)
    lastName = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    confirmPassword = serializers.CharField(write_only=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")

    def validate_email(self, value: str) -> str:
        normalized = value.strip().lower()
        if User.objects.filter(email__iexact=normalized).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized

    def validate(self, attrs):
        if attrs["password"] != attrs["confirmPassword"]:
            raise serializers.ValidationError({"confirmPassword": "Passwords do not match."})
        try:
            validate_password(attrs["password"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)}) from exc
        return attrs

    def create(self, validated_data):
        email = validated_data["email"]
        base_username = re.sub(r"[^a-zA-Z0-9._-]", "", email.split("@")[0])[:100] or "user"
        username = base_username
        while User.objects.filter(username=username).exists():
            username = f"{base_username[:100]}_{uuid.uuid4().hex[:6]}"

        user = User.objects.create_user(
            username=username,
            email=email,
            password=validated_data["password"],
            first_name=validated_data["firstName"].strip(),
            last_name=validated_data["lastName"].strip(),
            phone=validated_data.get("phone", "").strip(),
        )
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class ProfileUpdateSerializer(serializers.Serializer):
    firstName = serializers.CharField(max_length=150, required=False)
    lastName = serializers.CharField(max_length=150, required=False)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    address = UserAddressSerializer(required=False)

    def update(self, instance: User, validated_data):
        if "firstName" in validated_data:
            instance.first_name = validated_data["firstName"].strip()
        if "lastName" in validated_data:
            instance.last_name = validated_data["lastName"].strip()
        if "phone" in validated_data:
            instance.phone = validated_data["phone"].strip()
        instance.save()

        addr_data = validated_data.get("address")
        if addr_data:
            existing = instance.default_address
            defaults = {
                "full_name": addr_data["full_name"].strip(),
                "phone": addr_data.get("phone", instance.phone).strip(),
                "street": addr_data["street"].strip(),
                "city": addr_data["city"].strip(),
                "state": addr_data.get("state", "").strip(),
                "postal_code": addr_data["postal_code"].strip(),
                "country": addr_data["country"].strip(),
                "is_default": True,
            }
            if existing:
                for key, val in defaults.items():
                    setattr(existing, key, val)
                existing.save()
            else:
                UserAddress.objects.create(user=instance, **defaults)

        return instance


class ChangePasswordSerializer(serializers.Serializer):
    oldPassword = serializers.CharField(write_only=True)
    newPassword = serializers.CharField(write_only=True, min_length=8)
    confirmPassword = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["oldPassword"]):
            raise serializers.ValidationError({"oldPassword": "Current password is incorrect."})
        if attrs["newPassword"] != attrs["confirmPassword"]:
            raise serializers.ValidationError({"confirmPassword": "Passwords do not match."})
        try:
            validate_password(attrs["newPassword"], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"newPassword": list(exc.messages)}) from exc
        return attrs


class UserSessionSerializer(serializers.ModelSerializer):
    ipAddress = serializers.IPAddressField(source="ip_address", allow_null=True)
    userAgent = serializers.CharField(source="user_agent")
    isActive = serializers.BooleanField(source="is_active")
    createdAt = serializers.DateTimeField(source="created_at", format="%Y-%m-%dT%H:%M:%SZ")
    lastActivityAt = serializers.DateTimeField(source="last_activity_at", format="%Y-%m-%dT%H:%M:%SZ")
    expiresAt = serializers.DateTimeField(source="expires_at", format="%Y-%m-%dT%H:%M:%SZ")
    isCurrent = serializers.SerializerMethodField()

    class Meta:
        model = UserSession
        fields = [
            "id",
            "ipAddress",
            "userAgent",
            "isActive",
            "isCurrent",
            "createdAt",
            "lastActivityAt",
            "expiresAt",
        ]

    def get_isCurrent(self, obj) -> bool:
        current_jti = self.context.get("current_jti")
        return bool(current_jti and obj.refresh_jti == current_jti)
