from django.contrib import admin
from .models import Especie, Mascota, Favorito

class mascotaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'raza', 'sexo', 'edad', 'descripcion')
    list_filter = ('especie','sexo')
    search_fields = ('nombre','id')

class favoritoAdmin(admin.ModelAdmin):
    list_display = ('id', 'usuario', 'mascota')
    list_filter = ('usuario',)

admin.site.register(Especie)
admin.site.register(Mascota, mascotaAdmin)
admin.site.register(Favorito, favoritoAdmin)
