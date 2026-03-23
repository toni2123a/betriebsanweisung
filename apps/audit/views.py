from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from apps.common.mixins import TenantContextMixin
from apps.tenants.models import RoleChoices

from .models import AuditEvent
from .serializers import AuditEventSerializer


class AuditEventViewSet(TenantContextMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditEventSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        tenant = self.get_request_tenant(self.request)
        membership = self.request.membership
        if membership.role != RoleChoices.ADMIN:
            return AuditEvent.objects.none()
        return AuditEvent.objects.filter(tenant=tenant).select_related("actor", "tenant")
