from rest_framework import serializers
from .models import Especie, Favorito, Mascota


class EspecieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Especie
        fields = ["id", "nombre"]


class MascotaSerializer(serializers.ModelSerializer):
    especie_nombre = serializers.CharField(source="especie.nombre", read_only=True)

    class Meta:
        model = Mascota
        fields = [
            "id",
            "nombre",
            "especie",
            "especie_nombre",
            "raza",
            "sexo",
            "edad",
            "descripcion",
            "imagen",
        ]


class FavoritoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Favorito
        fields = ["id", "usuario", "mascota"]
        read_only_fields = ["usuario"]