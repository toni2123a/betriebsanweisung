from rest_framework.routers import DefaultRouter

from .views import KnowledgeTemplateViewSet, TemplateModuleViewSet

router = DefaultRouter()
router.register(r"kb/templates", KnowledgeTemplateViewSet, basename="kb-templates")
router.register(r"kb/modules", TemplateModuleViewSet, basename="kb-modules")

urlpatterns = router.urls
