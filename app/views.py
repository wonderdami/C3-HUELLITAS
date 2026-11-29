from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from .forms import MascotaForm, RegistroUsuarioForm
from .models import Especie, Mascota, Favorito
import requests
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST

def registro(request):
    if request.user.is_authenticated:
        return redirect("catalogo") 

    if request.method == "POST":
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)
            return redirect("catalogo")
    else:
        form = RegistroUsuarioForm()

    return render(request, "app/registro.html", {"form": form})

def detalle_mascota(request, mascota_id):
    mascota = get_object_or_404(Mascota.objects.select_related("especie"), id=mascota_id)
    es_favorito = False
    if request.user.is_authenticated:
        es_favorito = Favorito.objects.filter(usuario=request.user, mascota=mascota).exists()
    return render(
        request,
        "app/detalle.html",
        {"mascota": mascota, "es_favorito": es_favorito},
    )

def catalogo(request):
    especies = Especie.objects.all()
    especie_seleccionada = request.GET.get("especie")

    mascotas = Mascota.objects.select_related("especie").all()
    if especie_seleccionada:
        mascotas = mascotas.filter(especie_id=especie_seleccionada)

    context = {
        "mascotas": mascotas,
        "especies": especies,
        "especie_seleccionada": especie_seleccionada,
    }
    return render(request, "app/catalogo.html", context)


def intento_api(request):
    imagen_url = None
    error_api = None

    try:
        respuesta = requests.get(
            "https://dog.ceo/api/breeds/image/random",
            timeout=5,
        )
        respuesta.raise_for_status()
        datos = respuesta.json()

        if datos.get("status") == "success":
            imagen_url = datos.get("message")
        else:
            error_api = "La API externa no devolvió un estado exitoso."
    except requests.RequestException:
        error_api = "No se pudo consultar la API externa en este momento."

    return render(
        request,
        "app/intento_api.html",
        {
            "imagen_url": imagen_url,
            "error_api": error_api,
        },
    )
def es_staff(user):
    return user.is_staff

def registro(request):
    if request.method == "POST":
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)
            return redirect("catalogo")
    else:
        form = RegistroUsuarioForm()

    return render(request, "app/registro.html", {"form": form})


@login_required
@user_passes_test(lambda u: u.is_staff)
def gestion_mascotas(request):
    mascotas = Mascota.objects.select_related("especie").all()
    return render(request, "app/gestion.html", {"mascotas": mascotas})

@login_required
@require_POST
def favorito(request, mascota_id):
    mascota = get_object_or_404(Mascota, id=mascota_id)
    favorito, creado = Favorito.objects.get_or_create(
        usuario=request.user,
        mascota=mascota,
    )

    if not creado:
        favorito.delete()

    siguiente = request.POST.get("next") or ""
    if siguiente.startswith("/"):
        return redirect(siguiente)
    return redirect("detalle_mascota", mascota_id=mascota.id)

@login_required
def mis_favoritos(request):
    favoritos = (
        Favorito.objects.filter(usuario=request.user)
        .select_related("mascota", "mascota__especie")
    )
    return render(request, "app/favoritos.html", {"favoritos": favoritos})