"""URLs raíz de MiUmbral.

Las URLs de las apps de dominio (accounts, units, visits, parking y la API DRF)
se incorporarán conforme avancen los hitos de `task.md`.
"""

from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path


def home(request):
    return HttpResponse("MiUmbral — en construcción")


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("apps.accounts.urls")),
    path("", include("apps.core.urls")),
    path("unidades/", include("apps.units.urls")),
    path("residente/", include("apps.units.urls_portal")),
    path("conserjeria/", include("apps.visits.urls")),
    path("api/v1/parking/", include("apps.parking.urls")),
    path("api/v1/visits/", include("apps.visits.api_urls")),
    path("", home, name="home"),
]
