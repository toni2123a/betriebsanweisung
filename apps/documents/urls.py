from rest_framework.routers import DefaultRouter

from .views import AISuggestionViewSet, BADocumentViewSet, WizardSessionViewSet

router = DefaultRouter()
router.register(r"ba/documents", BADocumentViewSet, basename="ba-documents")
router.register(r"wizard/sessions", WizardSessionViewSet, basename="wizard-sessions")
router.register(r"ai", AISuggestionViewSet, basename="ai")

urlpatterns = router.urls
