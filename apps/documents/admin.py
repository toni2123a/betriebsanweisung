from django.contrib import admin

from .models import Approval, BADocument, BADocumentVersion, WizardSession


class BADocumentVersionInline(admin.TabularInline):
    model = BADocumentVersion
    extra = 0


@admin.register(BADocument)
class BADocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "tenant", "ba_type", "status", "current_version", "updated_at")
    list_filter = ("ba_type", "status")
    search_fields = ("title",)
    inlines = [BADocumentVersionInline]


@admin.register(Approval)
class ApprovalAdmin(admin.ModelAdmin):
    list_display = ("document", "action", "requested_by", "reviewed_by", "created_at")


@admin.register(WizardSession)
class WizardSessionAdmin(admin.ModelAdmin):
    list_display = ("tenant", "user", "ba_type", "status", "step_index", "updated_at")
