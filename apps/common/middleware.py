from apps.tenants.models import Membership, Tenant


class TenantContextMiddleware:
    """Resolves tenant context from X-Tenant-Slug header for API requests."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.tenant = None
        request.membership = None

        tenant_slug = request.headers.get("X-Tenant-Slug", "").strip().lower()
        if tenant_slug:
            tenant = Tenant.objects.filter(slug=tenant_slug, is_active=True).first()
            if tenant:
                request.tenant = tenant
                if request.user.is_authenticated:
                    membership = Membership.objects.filter(
                        tenant=tenant,
                        user=request.user,
                        is_active=True,
                    ).first()
                    request.membership = membership

        response = self.get_response(request)
        return response
