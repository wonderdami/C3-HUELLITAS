from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


def _validar_no_vacio(valor, nombre_campo):
    if isinstance(valor, str) and not valor.strip():
        raise ValidationError(f"El campo {nombre_campo} no puede quedar vacío.")


class Especie(models.Model):
    nombre = models.CharField(max_length=50, unique=True, verbose_name="Nombre Especie")
    descripcion = models.TextField(verbose_name="Descripción")

    def __str__(self):
        return self.nombre

class Mascota(models.Model):
    SEXO_OPCIONES = [
        ('Femenino', 'Femenino'),
        ('Masculino', 'Masculino'),
    ]
    nombre = models.CharField(max_length=50, verbose_name="Nombre Mascota")
    raza = models.CharField(max_length=100, verbose_name="Raza")
    descripcion = models.TextField(verbose_name="Descripción")
    sexo = models.CharField(max_length=10, choices=SEXO_OPCIONES,  verbose_name="Sexo")
    edad = models.PositiveIntegerField(verbose_name="Edad")
    imagen = models.URLField(blank=True, null=True, verbose_name="URL de la Imagen")
    especie = models.ForeignKey(Especie, on_delete=models.CASCADE, verbose_name="Especie")

    def clean(self):
        super().clean()
        _validar_no_vacio(self.nombre, "nombre")
        _validar_no_vacio(self.raza, "raza")
        _validar_no_vacio(self.descripcion, "descripción")

    def __str__(self):
        return f"{self.nombre} ({self.raza})"

class Favorito(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favoritos",
        verbose_name="Usuario",
    )
    mascota = models.ForeignKey(
        Mascota,
        on_delete=models.CASCADE,
        related_name="en_favoritos",
        verbose_name="Mascota",
    )
    class Meta:
            constraints = [
                models.UniqueConstraint(
                    fields=["usuario", "mascota"],
                    name="usuario_mascota_fav",
                )
            ]

    def __str__(self):
        return f"{self.usuario} - {self.mascota}"
