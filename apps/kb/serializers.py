from rest_framework import serializers

from .models import KnowledgeTemplate, TemplateModule


class TemplateModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = TemplateModule
        fields = ("id", "template", "key", "title", "guidance", "default_text", "is_required", "sort_order")
        read_only_fields = ("id",)


class KnowledgeTemplateSerializer(serializers.ModelSerializer):
    modules = TemplateModuleSerializer(many=True, read_only=True)

    class Meta:
        model = KnowledgeTemplate
        fields = (
            "id",
            "tenant",
            "code",
            "title",
            "ba_type",
            "revision",
            "status",
            "is_global",
            "description",
            "created_at",
            "updated_at",
            "modules",
        )
        read_only_fields = ("id", "created_at", "updated_at")
