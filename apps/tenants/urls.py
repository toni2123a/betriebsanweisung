from rest_framework.routers import DefaultRouter

from .views import BrandThemeViewSet, MembershipViewSet, TenantViewSet

router = DefaultRouter()
router.register(r"tenants", TenantViewSet, basename="tenant")
router.register(r"tenant-branding", BrandThemeViewSet, basename="tenant-branding")
router.register(r"tenant-memberships", MembershipViewSet, basename="tenant-memberships")

urlpatterns = router.urls
