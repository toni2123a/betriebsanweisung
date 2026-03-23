from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.common.mixins import TenantContextMixin

from .models import BrandTheme, Membership, RoleChoices, Tenant
from .permissions import CanEditTenantData, IsTenantAdmin
from .serializers import BrandThemeSerializer, MembershipSerializer, TenantSerializer


class TenantViewSet(TenantContextMixin, viewsets.ModelViewSet):
    serializer_class = TenantSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Tenant.objects.filter(memberships__user=self.request.user, memberships__is_active=True).distinct()

    def perform_create(self, serializer):
        tenant = serializer.save(is_active=True)
        Membership.objects.create(tenant=tenant, user=self.request.user, role=RoleChoices.ADMIN, is_active=True)
        BrandTheme.objects.get_or_create(tenant=tenant)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated])
    def members(self, request, pk=None):
        tenant = self.get_object()
        membership = Membership.objects.filter(tenant=tenant, user=request.user, is_active=True).first()
        if not membership:
            return Response({"detail": "Nicht berechtigt."}, status=status.HTTP_403_FORBIDDEN)
        members = Membership.objects.filter(tenant=tenant, is_active=True)
        return Response(MembershipSerializer(members, many=True).data)


class BrandThemeViewSet(TenantContextMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    serializer_class = BrandThemeSerializer
    permission_classes = [IsAuthenticated, CanEditTenantData]

    def get_object(self):
        tenant = self.get_request_tenant(self.request)
        theme, _ = BrandTheme.objects.get_or_create(tenant=tenant)
        return theme


class MembershipViewSet(TenantContextMixin, viewsets.ModelViewSet):
    serializer_class = MembershipSerializer
    permission_classes = [IsAuthenticated, IsTenantAdmin]

    def get_queryset(self):
        tenant = self.get_request_tenant(self.request)
        return Membership.objects.filter(tenant=tenant).select_related("user")

    def perform_create(self, serializer):
        serializer.save(tenant=self.get_request_tenant(self.request))

    def perform_update(self, serializer):
        serializer.save(tenant=self.get_request_tenant(self.request))
