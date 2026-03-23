from django.contrib import admin

from .models import KnowledgeTemplate, TemplateModule


class TemplateModuleInline(admin.TabularInline):
    model = TemplateModule
    extra = 0


@admin.register(KnowledgeTemplate)
class KnowledgeTemplateAdmin(admin.ModelAdmin):
    list_display = ("code", "title", "ba_type", "revision", "status", "is_global")
    list_filter = ("ba_type", "status", "is_global")
    search_fields = ("code", "title")
    inlines = [TemplateModuleInline]
