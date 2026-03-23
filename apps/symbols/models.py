from django.db import models


class SymbolCategoryChoices(models.TextChoices):
    GHS = "ghs", "GHS"
    BIO = "bio", "Biohazard"
    WARNING = "warning", "Warnzeichen"
    MANDATORY = "mandatory", "Gebotszeichen"
    PROHIBITION = "prohibition", "Verbotszeichen"
    EMERGENCY = "emergency", "Rettungszeichen"
    FIRE = "fire", "Brandschutzzeichen"


class SymbolSet(models.Model):
    tenant = models.ForeignKey("tenants.Tenant", null=True, blank=True, on_delete=models.CASCADE, related_name="symbol_sets")
    name = models.CharField(max_length=255)
    authority = models.CharField(max_length=255)
    license_type = models.CharField(max_length=255)
    allowed_use = models.TextField(blank=True)
    proof_url = models.URLField(blank=True)
    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name


class Symbol(models.Model):
    symbol_set = models.ForeignKey(SymbolSet, on_delete=models.CASCADE, related_name="symbols")
    code = models.CharField(max_length=64)
    label = models.CharField(max_length=255)
    category = models.CharField(max_length=16, choices=SymbolCategoryChoices.choices)
    asset_url = models.URLField()
    legal_note = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("symbol_set", "code")
        ordering = ("category", "code")

    def __str__(self):
        return f"{self.symbol_set.name}:{self.code}"
