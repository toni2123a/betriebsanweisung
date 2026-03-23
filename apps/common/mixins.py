from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.tenants.models import Membership


class TenantContextMixin:
    def get_request_tenant(self, request):
        tenant = getattr(request, "tenant", None)
        if not tenant:
            raise ValidationError("X-Tenant-Slug Header fehlt oder ist ungueltig.")

        membership = getattr(request, "membership", None)
        if not membership and request.user.is_authenticated:
            membership = Membership.objects.filter(
                tenant=tenant,
                user=request.user,
                is_active=True,
            ).first()
            request.membership = membership

        if not membership:
            raise PermissionDenied("Keine aktive Mitgliedschaft fuer diesen Mandanten.")
        return tenant
