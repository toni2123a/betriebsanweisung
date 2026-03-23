from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.common.mixins import TenantContextMixin
from apps.tenants.models import RoleChoices

from .models import KnowledgeTemplate, TemplateModule, TemplateStatusChoices
from .serializers import KnowledgeTemplateSerializer, TemplateModuleSerializer


class KnowledgeTemplateViewSet(TenantContextMixin, viewsets.ModelViewSet):
    serializer_class = KnowledgeTemplateSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        tenant = getattr(self.request, "tenant", None)
        queryset = KnowledgeTemplate.objects.all().prefetch_related("modules")
        if tenant and getattr(self.request, "membership", None):
            return (queryset.filter(is_global=True) | queryset.filter(tenant=tenant)).distinct()
        return queryset.filter(is_global=True)

    def _require_editor(self):
        membership = self.request.membership
        if membership.role not in (RoleChoices.ADMIN, RoleChoices.AUTHOR):
            raise PermissionDenied("Keine Berechtigung fuer Template-Aenderungen.")

    def perform_create(self, serializer):
        tenant = self.get_request_tenant(self.request)
        self._require_editor()
        serializer.save(tenant=tenant, is_global=False)

    def perform_update(self, serializer):
        self.get_request_tenant(self.request)
        self._require_editor()
        serializer.save()

    def perform_destroy(self, instance):
        self.get_request_tenant(self.request)
        self._require_editor()
        instance.delete()

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        template = self.get_object()
        membership = self.request.membership
        if not membership or membership.role != RoleChoices.ADMIN:
            return Response({"detail": "Nur Admin darf veroefentlichen."}, status=status.HTTP_403_FORBIDDEN)
        template.status = TemplateStatusChoices.PUBLISHED
        template.save(update_fields=["status", "updated_at"])
        return Response(self.get_serializer(template).data)


class TemplateModuleViewSet(TenantContextMixin, viewsets.ModelViewSet):
    serializer_class = TemplateModuleSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        template_id = self.request.query_params.get("template")
        queryset = TemplateModule.objects.all().select_related("template")
        if template_id:
            queryset = queryset.filter(template_id=template_id)
        tenant = self.get_request_tenant(self.request)
        return queryset.filter(template__tenant=tenant)

    def _require_editor(self):
        membership = self.request.membership
        if membership.role not in (RoleChoices.ADMIN, RoleChoices.AUTHOR):
            raise PermissionDenied("Keine Berechtigung fuer Modul-Aenderungen.")

    def perform_create(self, serializer):
        template = serializer.validated_data["template"]
        tenant = self.get_request_tenant(self.request)
        self._require_editor()
        if template.tenant_id != tenant.id:
            raise PermissionDenied("Template gehoert nicht zum aktiven Mandanten.")
        serializer.save()

    def perform_update(self, serializer):
        self.get_request_tenant(self.request)
        self._require_editor()
        serializer.save()

    def perform_destroy(self, instance):
        self.get_request_tenant(self.request)
        self._require_editor()
        instance.delete()
