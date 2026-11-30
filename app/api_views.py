from rest_framework import permissions, viewsets
from rest_framework.exceptions import ValidationError
from .models import Especie, Favorito, Mascota
from .serializers import EspecieSerializer, FavoritoSerializer, MascotaSerializer


class EspecieViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Especie.objects.all()
    serializer_class = EspecieSerializer
    permission_classes = [permissions.AllowAny]


class MascotaViewSet(viewsets.ModelViewSet):
    queryset = Mascota.objects.select_related("especie").all()
    serializer_class = MascotaSerializer
    permission_classes = [permissions.IsAdminUser]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]


class FavoritoViewSet(viewsets.ModelViewSet):
    serializer_class = FavoritoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Favorito.objects.filter(usuario=self.request.user).select_related("mascota")

    def perform_create(self, serializer):
        mascota = serializer.validated_data["mascota"]
        if Favorito.objects.filter(usuario=self.request.user, mascota=mascota).exists():
            raise ValidationError({"mascota": "Esta mascota ya está en tus favoritos."})
        serializer.save(usuario=self.request.user)