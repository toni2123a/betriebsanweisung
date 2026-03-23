from .models import AuditEvent


def log_event(*, event_type: str, entity_type: str, entity_id: str, tenant=None, actor=None, payload=None):
    AuditEvent.objects.create(
        event_type=event_type,
        entity_type=entity_type,
        entity_id=str(entity_id),
        tenant=tenant,
        actor=actor,
        payload=payload or {},
    )
