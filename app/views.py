import os
import unicodedata
import requests
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .forms import RegistroUsuarioForm
from .models import Especie, Favorito, Mascota

RAZAS_ES_EN = {
    "bichon maltes": "Maltese",
    "pastor aleman": "German Shepherd",
    "bulldog frances": "French Bulldog",
    "bulldog ingles": "Bulldog",
    "caniche": "Poodle",
    "salchicha": "Dachshund",
    "golden": "Golden Retriever",
    "labrador": "Labrador Retriever",
    "siames": "Siamese",
    "persa": "Persian",
    "bengali": "Bengal",
    "angora": "Turkish Angora",
    "domestico": "American Shorthair",
}

APIS_EXTERNA = {
    "dog": (
        "https://api.thedogapi.com/v1/breeds/search",
        "https://cdn2.thedogapi.com/images/{ref}.jpg",
        "THE_DOG_API_KEY",
    ),
    "cat": (
        "https://api.thecatapi.com/v1/breeds/search",
        "https://cdn2.thecatapi.com/images/{ref}.jpg",
        "THE_CAT_API_KEY",
    ),
}


def _normalizar_texto(texto):
    sin_tildes = "".join(
        c
        for c in unicodedata.normalize("NFKD", texto)
        if not unicodedata.combining(c)
    )
    return sin_tildes.strip().lower()


def _tipo_especie(especie_nombre):
    nombre = _normalizar_texto(especie_nombre or "")
    if any(p in nombre for p in ("gato", "cat", "felin")):
        return "cat"
    if any(p in nombre for p in ("perro", "dog", "canin")):
        return "dog"
    return None


def _terminos_busqueda(raza_limpia):
    clave = _normalizar_texto(raza_limpia)
    terminos = []
    if clave in RAZAS_ES_EN:
        terminos.append(RAZAS_ES_EN[clave])
    terminos.append(raza_limpia)
    if clave != raza_limpia.lower():
        terminos.append(clave)
    return list(dict.fromkeys(terminos))


def _consultar_the_pet_api(tipo, terminos):
    search_url, img_template, env_var = APIS_EXTERNA[tipo]
    api_key = os.environ.get(env_var, "").strip()
    if not api_key:
        return None, None, False

    headers = {"x-api-key": api_key}
    for termino in terminos:
        resp = requests.get(search_url, params={"q": termino}, headers=headers, timeout=8)
        if resp.status_code in (401, 403):
            return None, None, False
        resp.raise_for_status()
        resultados = resp.json()
        if resultados:
            datos = resultados[0]
            peso = datos.get("weight", {}).get("metric") or "No informado"
            info_raza = {
                "nombre": datos.get("name") or termino,
                "temperamento": datos.get("temperament") or "No informado",
                "esperanza_vida": datos.get("life_span") or "No informada",
                "tamano_peso": f"{peso} kg" if peso != "No informado" else peso,
                "origen": datos.get("origin") or "No informado",
            }
            ref_img_id = datos.get("reference_image_id")
            imagen_url = img_template.format(ref=ref_img_id) if ref_img_id else None
            return info_raza, imagen_url, True
    return None, None, True


def _consultar_dogapi_publica(terminos):
    resp = requests.get(
        "https://dogapi.dog/api/v2/breeds", params={"page[size]": 1000}, timeout=8
    )
    resp.raise_for_status()
    razas = resp.json().get("data", [])

    for termino in terminos:
        objetivo = _normalizar_texto(termino)
        coincidencia = next(
            (b for b in razas if objetivo in _normalizar_texto(b.get("attributes", {}).get("name", ""))),
            None,
        )
        if coincidencia:
            attr = coincidencia.get("attributes", {})
            life = attr.get("life") or {}
            if life.get("min") and life.get("max"):
                esperanza = f"{life['min']} - {life['max']} años"
            else:
                esperanza = "No informada"

            peso_h = attr.get("female_weight") or {}
            peso_m = attr.get("male_weight") or {}
            peso_min = peso_h.get("min") or peso_m.get("min")
            peso_max = peso_m.get("max") or peso_h.get("max")
            peso_txt = f"{peso_min} - {peso_max} kg" if peso_min and peso_max else "No informado"

            traits = attr.get("traits") or {}
            temperamentos = traits.get("temperament") or []
            temperamento = ", ".join(temperamentos) if temperamentos else "No informado"

            origin = attr.get("origin") or {}
            origen = origin.get("country") or origin.get("region") or "No informado"

            imagenes = attr.get("images") or []
            imagen_url = imagenes[0].get("medium") or imagenes[0].get("url") if imagenes else None

            info_raza = {
                "nombre": attr.get("name") or termino,
                "temperamento": temperamento,
                "esperanza_vida": esperanza,
                "tamano_peso": peso_txt,
                "origen": origen,
            }
            return info_raza, imagen_url
    return None, None


def _consultar_catapi_publica(terminos):
    resp = requests.get("https://catfact.ninja/breeds", params={"limit": 100}, timeout=8)
    resp.raise_for_status()
    razas = resp.json().get("data", [])

    for termino in terminos:
        objetivo = _normalizar_texto(termino)
        coincidencia = next(
            (b for b in razas if objetivo in _normalizar_texto(b.get("breed", ""))),
            None,
        )
        if coincidencia:
            nombre_raza = coincidencia.get("breed") or termino
            pelaje = coincidencia.get("coat") or "No informado"
            patron = coincidencia.get("pattern") or "No informado"
            info_raza = {
                "nombre": nombre_raza,
                "temperamento": f"Pelaje: {pelaje} · Patrón: {patron}",
                "esperanza_vida": "12 - 18 años (referencial)",
                "tamano_peso": "3 - 6 kg (referencial)",
                "origen": coincidencia.get("country") or coincidencia.get("origin") or "No informado",
            }
            imagen_url = None
            try:
                wiki_slug = nombre_raza.replace(" ", "_")
                wiki_resp = requests.get(
                    f"https://en.wikipedia.org/api/rest_v1/page/summary/{wiki_slug}",
                    headers={"User-Agent": "HuellitasValparaiso/1.0"},
                    timeout=5,
                )
                if wiki_resp.status_code == 200:
                    imagen_url = wiki_resp.json().get("thumbnail", {}).get("source")
            except requests.RequestException:
                pass
            return info_raza, imagen_url
    return None, None


def _consultar_api_raza(raza_consulta, especie_nombre=None):
    """Consulta APIs externas de razas (con API key si existe, o fallback público)."""
    raza_limpia = (raza_consulta or "").strip()
    if not raza_limpia:
        return None, None, "No se indicó una raza para consultar en la API externa."

    terminos = _terminos_busqueda(raza_limpia)
    tipo = _tipo_especie(especie_nombre)
    tipos = [tipo] if tipo else ["dog", "cat"]

    try:
        for t in tipos:
            info, img, key_valida = _consultar_the_pet_api(t, terminos)
            if info:
                return info, img, None
            if not key_valida:
                if t == "dog":
                    info, img = _consultar_dogapi_publica(terminos)
                else:
                    info, img = _consultar_catapi_publica(terminos)
                if info:
                    return info, img, None

        return (
            None,
            None,
            f"No se encontró información de la raza '{raza_limpia}' en la API externa.",
        )
    except requests.RequestException as exc:
        return None, None, f"No fue posible conectar con la API externa en este momento ({exc})."


def home(request):
    return render(request, "app/home.html")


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

    info_raza, imagen_api_url, error_api = _consultar_api_raza(
        mascota.raza, mascota.especie.nombre
    )
    return render(
        request,
        "app/detalle.html",
        {
            "mascota": mascota,
            "es_favorito": es_favorito,
            "info_raza": info_raza,
            "imagen_api_url": imagen_api_url,
            "error_api": error_api,
        },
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


def intento_api(request, mascota_id=None):
    mascota = None
    especie_nombre = None
    raza_consulta = request.GET.get("raza", "").strip()

    if mascota_id is not None:
        mascota = get_object_or_404(Mascota.objects.select_related("especie"), id=mascota_id)
        raza_consulta = mascota.raza
        especie_nombre = mascota.especie.nombre

    info_raza, imagen_url, error_api = _consultar_api_raza(raza_consulta, especie_nombre)

    return render(
        request,
        "app/intento_api.html",
        {
            "mascota": mascota,
            "raza_consulta": raza_consulta,
            "info_raza": info_raza,
            "imagen_url": imagen_url,
            "error_api": error_api,
        },
    )


def es_staff(user):
    return user.is_staff


@login_required
@user_passes_test(es_staff)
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