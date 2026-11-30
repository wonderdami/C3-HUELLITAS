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

    def validate(self, attrs):
        for campo in ("nombre", "raza", "descripcion"):
            valor = attrs.get(campo)
            if isinstance(valor, str) and not valor.strip():
                raise serializers.ValidationError(
                    {campo: "Este campo es obligatorio y no puede estar vacío."}
                )
        return attrs


class FavoritoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Favorito
        fields = ["id", "usuario", "mascota"]
        read_only_fields = ["usuario"]