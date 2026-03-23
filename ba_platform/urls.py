from django.contrib import admin
from django.urls import include, path

from .views import HomeView

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/", include("apps.tenants.urls")),
    path("api/", include("apps.kb.urls")),
    path("api/", include("apps.documents.urls")),
    path("api/", include("apps.symbols.urls")),
    path("api/", include("apps.audit.urls")),
]
