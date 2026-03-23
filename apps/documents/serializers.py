from rest_framework import serializers

from .models import Approval, BADocument, BADocumentVersion, WizardSession


class BADocumentVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BADocumentVersion
        fields = ("id", "document", "version_number", "content", "change_note", "created_by", "created_at")
        read_only_fields = ("id", "created_by", "created_at", "version_number")


class BADocumentSerializer(serializers.ModelSerializer):
    latest_content = serializers.SerializerMethodField()

    class Meta:
        model = BADocument
        fields = (
            "id",
            "tenant",
            "title",
            "ba_type",
            "template",
            "status",
            "current_version",
            "created_by",
            "approved_by",
            "approved_at",
            "created_at",
            "updated_at",
            "latest_content",
        )
        read_only_fields = (
            "id",
            "tenant",
            "status",
            "current_version",
            "created_by",
            "approved_by",
            "approved_at",
            "created_at",
            "updated_at",
            "latest_content",
        )

    def get_latest_content(self, obj):
        latest = obj.versions.order_by("-version_number").first()
        return latest.content if latest else {}


class ApprovalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Approval
        fields = ("id", "document", "action", "requested_by", "reviewed_by", "note", "created_at")
        read_only_fields = ("id", "requested_by", "reviewed_by", "created_at")


class WizardSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WizardSession
        fields = ("id", "tenant", "user", "ba_type", "step_index", "answers", "status", "created_at", "updated_at")
        read_only_fields = ("id", "tenant", "user", "status", "created_at", "updated_at")
