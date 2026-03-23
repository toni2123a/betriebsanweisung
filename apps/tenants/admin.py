from django.contrib import admin

from .models import BrandTheme, Membership, Tenant


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "industry", "is_active")
    search_fields = ("name", "slug")


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("tenant", "user", "role", "is_active")
    list_filter = ("role", "is_active")


@admin.register(BrandTheme)
class BrandThemeAdmin(admin.ModelAdmin):
    list_display = ("tenant", "primary_color", "secondary_color")
