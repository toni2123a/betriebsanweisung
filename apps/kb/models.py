from django.db import models


class BATypeChoices(models.TextChoices):
    HAZARDOUS_SUBSTANCE = "hazardous_substance", "Gefahrstoff"
    BIOLOGICAL_AGENT = "biological_agent", "Biostoff"
    WORK_EQUIPMENT = "work_equipment", "Arbeitsmittel"


class TemplateStatusChoices(models.TextChoices):
    DRAFT = "draft", "Entwurf"
    REVIEWED = "reviewed", "Geprueft"
    PUBLISHED = "published", "Veroeffentlicht"
    DEPRECATED = "deprecated", "Abgeloest"


class KnowledgeTemplate(models.Model):
    tenant = models.ForeignKey("tenants.Tenant", null=True, blank=True, on_delete=models.CASCADE, related_name="templates")
    code = models.CharField(max_length=64)
    title = models.CharField(max_length=255)
    ba_type = models.CharField(max_length=32, choices=BATypeChoices.choices)
    revision = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=16, choices=TemplateStatusChoices.choices, default=TemplateStatusChoices.DRAFT)
    is_global = models.BooleanField(default=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("tenant", "code", "revision")
        ordering = ("ba_type", "code", "-revision")

    def __str__(self) -> str:
        return f"{self.code} v{self.revision}"


class TemplateModule(models.Model):
    template = models.ForeignKey(KnowledgeTemplate, on_delete=models.CASCADE, related_name="modules")
    key = models.CharField(max_length=64)
    title = models.CharField(max_length=255)
    guidance = models.TextField(blank=True)
    default_text = models.TextField(blank=True)
    is_required = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=10)

    class Meta:
        unique_together = ("template", "key")
        ordering = ("sort_order", "id")

    def __str__(self) -> str:
        return f"{self.template.code}:{self.key}"
