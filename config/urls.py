"""URLs raíz de MiUmbral."""

from django.contrib import admin
from django.urls import include, path

from apps.accounts.views import home_view

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("apps.accounts.urls")),
    path("", include("apps.core.urls")),
    path("unidades/", include("apps.units.urls")),
    path("residente/", include("apps.units.urls_portal")),
    path("conserjeria/", include("apps.visits.urls")),
    path("api/v1/parking/", include("apps.parking.urls")),
    path("api/v1/visits/", include("apps.visits.api_urls")),
    path("", home_view, name="home"),
]
