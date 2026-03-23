from django.db import models

from apps.kb.models import BATypeChoices


class DocumentStatusChoices(models.TextChoices):
    DRAFT = "draft", "Entwurf"
    IN_REVIEW = "in_review", "In Pruefung"
    APPROVED = "approved", "Freigegeben"
    REJECTED = "rejected", "Abgelehnt"


class BADocument(models.Model):
    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="documents")
    title = models.CharField(max_length=255)
    ba_type = models.CharField(max_length=32, choices=BATypeChoices.choices)
    template = models.ForeignKey("kb.KnowledgeTemplate", null=True, blank=True, on_delete=models.SET_NULL, related_name="documents")
    status = models.CharField(max_length=16, choices=DocumentStatusChoices.choices, default=DocumentStatusChoices.DRAFT)
    current_version = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="created_documents")
    approved_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="approved_documents")
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-updated_at",)

    def __str__(self):
        return f"{self.title} ({self.tenant.slug})"


class BADocumentVersion(models.Model):
    document = models.ForeignKey(BADocument, on_delete=models.CASCADE, related_name="versions")
    version_number = models.PositiveIntegerField()
    content = models.JSONField(default=dict)
    change_note = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="document_versions")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("document", "version_number")
        ordering = ("-version_number",)

    def __str__(self):
        return f"{self.document_id} v{self.version_number}"


class ApprovalActionChoices(models.TextChoices):
    SUBMITTED = "submitted", "Eingereicht"
    APPROVED = "approved", "Freigegeben"
    REJECTED = "rejected", "Abgelehnt"


class Approval(models.Model):
    document = models.ForeignKey(BADocument, on_delete=models.CASCADE, related_name="approvals")
    action = models.CharField(max_length=16, choices=ApprovalActionChoices.choices)
    requested_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="requested_approvals")
    reviewed_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="reviewed_approvals")
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)


class WizardStatusChoices(models.TextChoices):
    ACTIVE = "active", "Aktiv"
    COMPLETED = "completed", "Abgeschlossen"


class WizardSession(models.Model):
    tenant = models.ForeignKey("tenants.Tenant", on_delete=models.CASCADE, related_name="wizard_sessions")
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="wizard_sessions")
    ba_type = models.CharField(max_length=32, choices=BATypeChoices.choices)
    step_index = models.PositiveIntegerField(default=0)
    answers = models.JSONField(default=dict)
    status = models.CharField(max_length=16, choices=WizardStatusChoices.choices, default=WizardStatusChoices.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-updated_at",)
