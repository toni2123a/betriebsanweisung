from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    fieldsets = DjangoUserAdmin.fieldsets + (("Profil", {"fields": ("full_name", "is_email_verified")}),)
    list_display = ("email", "username", "full_name", "is_staff", "is_active")
    ordering = ("email",)
