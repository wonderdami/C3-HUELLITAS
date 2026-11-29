from rest_framework import permissions, viewsets
from .models import Especie, Favorito, Mascota
from .serializers import EspecieSerializer, FavoritoSerializer, MascotaSerializer


class EspecieViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Especie.objects.all()
    serializer_class = EspecieSerializer
    permission_classes = [permissions.AllowAny]


class MascotaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Mascota.objects.select_related("especie").all()
    serializer_class = MascotaSerializer
    permission_classes = [permissions.AllowAny]


class FavoritoViewSet(viewsets.ModelViewSet):
    serializer_class = FavoritoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Favorito.objects.filter(usuario=self.request.user).select_related("mascota")

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)