from django.db import models


class RoleChoices(models.TextChoices):
    ADMIN = "admin", "Admin"
    AUTHOR = "author", "Ersteller"
    READER = "reader", "Leser"


class Tenant(models.Model):
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=64, unique=True)
    industry = models.CharField(max_length=128, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class BrandTheme(models.Model):
    tenant = models.OneToOneField(Tenant, on_delete=models.CASCADE, related_name="brand_theme")
    logo_url = models.URLField(blank=True)
    primary_color = models.CharField(max_length=7, default="#005F73")
    secondary_color = models.CharField(max_length=7, default="#E9D8A6")
    header_text = models.CharField(max_length=255, blank=True)
    footer_text = models.CharField(max_length=255, blank=True)

    def __str__(self) -> str:
        return f"Branding {self.tenant.slug}"


class Membership(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=16, choices=RoleChoices.choices)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("tenant", "user")

    def __str__(self) -> str:
        return f"{self.user.email} - {self.tenant.slug} ({self.role})"
