from django.db import models
from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from apps.common.mixins import TenantContextMixin
from apps.tenants.models import RoleChoices

from .models import Symbol, SymbolSet
from .serializers import SymbolSerializer, SymbolSetSerializer


class SymbolSetViewSet(TenantContextMixin, viewsets.ModelViewSet):
    serializer_class = SymbolSetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        tenant = getattr(self.request, "tenant", None)
        queryset = SymbolSet.objects.prefetch_related("symbols")
        if not tenant:
            return queryset.filter(tenant__isnull=True, is_active=True)
        return queryset.filter(is_active=True).filter(models.Q(tenant__isnull=True) | models.Q(tenant=tenant))

    def _require_admin(self):
        membership = self.request.membership
        if membership.role != RoleChoices.ADMIN:
            raise PermissionDenied("Nur Admin darf Symbolsets pflegen.")

    def perform_create(self, serializer):
        tenant = self.get_request_tenant(self.request)
        self._require_admin()
        serializer.save(tenant=tenant)

    def perform_update(self, serializer):
        self.get_request_tenant(self.request)
        self._require_admin()
        serializer.save()

    def perform_destroy(self, instance):
        self.get_request_tenant(self.request)
        self._require_admin()
        instance.delete()


class SymbolViewSet(TenantContextMixin, viewsets.ModelViewSet):
    serializer_class = SymbolSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        tenant = self.get_request_tenant(self.request)
        return Symbol.objects.select_related("symbol_set").filter(
            models.Q(symbol_set__tenant__isnull=True) | models.Q(symbol_set__tenant=tenant),
            is_active=True,
            symbol_set__is_active=True,
        )

    def _require_admin(self):
        membership = self.request.membership
        if membership.role != RoleChoices.ADMIN:
            raise PermissionDenied("Nur Admin darf Symbole pflegen.")

    def perform_create(self, serializer):
        symbol_set = serializer.validated_data["symbol_set"]
        tenant = self.get_request_tenant(self.request)
        self._require_admin()
        if symbol_set.tenant_id and symbol_set.tenant_id != tenant.id:
            raise PermissionDenied("Symbolset gehoert nicht zum aktiven Mandanten.")
        serializer.save()

    def perform_update(self, serializer):
        self.get_request_tenant(self.request)
        self._require_admin()
        serializer.save()

    def perform_destroy(self, instance):
        self.get_request_tenant(self.request)
        self._require_admin()
        instance.delete()
