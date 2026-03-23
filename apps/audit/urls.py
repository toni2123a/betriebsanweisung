from rest_framework.routers import DefaultRouter

from .views import AuditEventViewSet

router = DefaultRouter()
router.register(r"audit/events", AuditEventViewSet, basename="audit-events")

urlpatterns = router.urls
