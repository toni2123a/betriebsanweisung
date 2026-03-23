from rest_framework import serializers

from .models import AuditEvent


class AuditEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditEvent
        fields = ("id", "tenant", "actor", "event_type", "entity_type", "entity_id", "payload", "created_at")
