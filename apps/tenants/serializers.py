from rest_framework import serializers

from .models import BrandTheme, Membership, Tenant


class TenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = ("id", "name", "slug", "industry", "is_active", "created_at")
        read_only_fields = ("id", "is_active", "created_at")


class BrandThemeSerializer(serializers.ModelSerializer):
    class Meta:
        model = BrandTheme
        fields = ("tenant", "logo_url", "primary_color", "secondary_color", "header_text", "footer_text")
        read_only_fields = ("tenant",)


class MembershipSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = Membership
        fields = ("id", "tenant", "user", "user_email", "role", "is_active", "created_at")
        read_only_fields = ("id", "created_at")
