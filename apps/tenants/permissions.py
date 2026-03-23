from rest_framework.permissions import BasePermission

from .models import Membership, RoleChoices


def _resolve_membership(request):
    membership = getattr(request, "membership", None)
    tenant = getattr(request, "tenant", None)
    if membership:
        return membership
    if tenant and request.user.is_authenticated:
        membership = Membership.objects.filter(tenant=tenant, user=request.user, is_active=True).first()
        request.membership = membership
        return membership
    return None


class IsTenantAdmin(BasePermission):
    def has_permission(self, request, view):
        membership = _resolve_membership(request)
        return bool(membership and membership.role == RoleChoices.ADMIN and membership.is_active)


class CanEditTenantData(BasePermission):
    def has_permission(self, request, view):
        membership = _resolve_membership(request)
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return bool(membership and membership.is_active)
        return bool(membership and membership.role in (RoleChoices.ADMIN, RoleChoices.AUTHOR) and membership.is_active)
