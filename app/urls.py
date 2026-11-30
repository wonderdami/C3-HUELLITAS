from django.contrib.auth import views as auth_views
from django.urls import path, include
from . import views, api_views
from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register(r"especies", api_views.EspecieViewSet, basename="especie")
router.register(r"mascotas", api_views.MascotaViewSet, basename="mascota")
router.register(r"favoritos", api_views.FavoritoViewSet, basename="favorito")

urlpatterns = [
    path("", views.home, name="home"),
    path("catalogo/", views.catalogo, name="catalogo"),
    path("registro/", views.registro, name="registro"),
    path("login/", auth_views.LoginView.as_view(template_name="app/login.html"), name="login",),
    path("mascota/<int:mascota_id>/", views.detalle_mascota, name="detalle_mascota"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("intento_api/", views.intento_api, name="intento_api"),
    path("gestion-mascotas/", views.gestion_mascotas, name="gestion_mascotas"),
    path("api/", include(router.urls)),
    path("mascota/<int:mascota_id>/favorito/", views.favorito, name="favorito"),
    path("mis-favoritos/", views.mis_favoritos, name="mis_favoritos"),
    path("mascota/<int:mascota_id>/info-raza/", views.intento_api, name="info_raza"),
]