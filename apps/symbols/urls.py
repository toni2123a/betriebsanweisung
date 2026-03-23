from rest_framework.routers import DefaultRouter

from .views import SymbolSetViewSet, SymbolViewSet

router = DefaultRouter()
router.register(r"symbols/sets", SymbolSetViewSet, basename="symbol-sets")
router.register(r"symbols/items", SymbolViewSet, basename="symbols")

urlpatterns = router.urls
