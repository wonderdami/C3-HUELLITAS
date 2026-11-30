from unittest.mock import Mock, patch
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError as DjangoValidationError
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from .models import Especie, Favorito, Mascota


class HuellitasTests(TestCase):
    def setUp(self):
        self.especie_perro = Especie.objects.create(
            nombre="Perro", descripcion="Caninos rescatados"
        )
        self.especie_gato = Especie.objects.create(
            nombre="Gato", descripcion="Felinos rescatados"
        )
        self.mascota_perro = Mascota.objects.create(
            nombre="Adhara",
            especie=self.especie_perro,
            raza="Bichón Maltés",
            sexo="Femenino",
            edad=3,
            descripcion="Muy cariñosa y tranquila",
        )
        self.mascota_gato = Mascota.objects.create(
            nombre="Lilith",
            especie=self.especie_gato,
            raza="Doméstico",
            sexo="Femenino",
            edad=2,
            descripcion="Curiosa y juguetona",
        )
        self.adoptante1 = User.objects.create_user(
            username="adoptante_a", password="Password123!"
        )
        self.adoptante2 = User.objects.create_user(
            username="adoptante_b", password="Password123!"
        )
        self.staff = User.objects.create_user(
            username="staff_user", password="Password123!", is_staff=True
        )
        self.api = APIClient()

    def test_rn01_modelo_rechaza_campos_en_blanco(self):
        mascota_invalida = Mascota(
            nombre="   ",
            especie=self.especie_perro,
            raza="Maltese",
            sexo="Masculino",
            edad=1,
            descripcion="   ",
        )
        with self.assertRaises(DjangoValidationError):
            mascota_invalida.full_clean()

    def test_req01_registro_crea_adoptante_sin_privilegios(self):
        resp = self.client.post(
            reverse("registro"),
            {
                "username": "nuevo_adoptante",
                "password1": "ClaveSegura123!",
                "password2": "ClaveSegura123!",
            },
        )
        self.assertRedirects(resp, reverse("catalogo"))
        usuario = User.objects.get(username="nuevo_adoptante")
        self.assertFalse(usuario.is_staff)
        self.assertFalse(usuario.is_superuser)

    @patch("app.views.requests.get")
    def test_req04_y_req10_detalle_consulta_api_segun_especie(self, mock_get):
        mock_cat = Mock()
        mock_cat.status_code = 200
        mock_cat.raise_for_status.return_value = None
        mock_cat.json.return_value = {
            "data": [
                {
                    "breed": "American Shorthair",
                    "country": "United States",
                    "origin": "Natural",
                    "coat": "Short",
                    "pattern": "Tabby",
                }
            ]
        }
        mock_wiki = Mock()
        mock_wiki.status_code = 200
        mock_wiki.json.return_value = {
            "thumbnail": {"source": "https://example.com/cat.jpg"}
        }
        mock_get.side_effect = [mock_cat, mock_wiki]

        resp = self.client.get(reverse("detalle_mascota", args=[self.mascota_gato.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "American Shorthair")
        self.assertIn("catfact.ninja", mock_get.call_args_list[0][0][0])

    @patch("app.views.requests.get")
    def test_req10_detalle_perro_usa_dogapi_publica(self, mock_get):
        mock_dog = Mock()
        mock_dog.status_code = 200
        mock_dog.raise_for_status.return_value = None
        mock_dog.json.return_value = {
            "data": [
                {
                    "attributes": {
                        "name": "Maltese",
                        "life": {"min": 12, "max": 14},
                        "female_weight": {"min": 3, "max": 4},
                        "male_weight": {"min": 3, "max": 4},
                        "traits": {"temperament": ["affectionate", "playful"]},
                        "origin": {"country": "Malta"},
                        "images": [{"medium": "https://images.dogapi.dog/maltese.jpg"}],
                    }
                }
            ]
        }
        mock_get.return_value = mock_dog

        resp = self.client.get(reverse("detalle_mascota", args=[self.mascota_perro.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Maltese")
        self.assertIn("dogapi.dog", mock_get.call_args[0][0])

    def test_req06_07_08_y_rn02_favoritos_web(self):
        self.client.login(username="adoptante_a", password="Password123!")
        self.client.post(reverse("favorito", args=[self.mascota_perro.id]))
        self.assertTrue(
            Favorito.objects.filter(
                usuario=self.adoptante1, mascota=self.mascota_perro
            ).exists()
        )

        # adoptante_b no debe ver los favoritos de adoptante_a (RN02)
        self.client.login(username="adoptante_b", password="Password123!")
        resp = self.client.get(reverse("mis_favoritos"))
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, self.mascota_perro.nombre)

    def test_req09_api_mascotas_permisos_y_rn01(self):
        # Lectura pública permitida
        resp = self.api.get("/api/mascotas/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        # Creación denegada a adoptante normal
        self.api.force_authenticate(user=self.adoptante1)
        payload = {
            "nombre": "Rocky",
            "especie": self.especie_perro.id,
            "raza": "Maltese",
            "sexo": "Masculino",
            "edad": 4,
            "descripcion": "Perro sociable",
        }
        resp = self.api.post("/api/mascotas/", payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

        # Staff sí puede crear y editar, pero RN01 rechaza espacios en blanco
        self.api.force_authenticate(user=self.staff)
        resp_bad = self.api.post(
            "/api/mascotas/", {**payload, "nombre": "   "}, format="json"
        )
        self.assertEqual(resp_bad.status_code, status.HTTP_400_BAD_REQUEST)

        resp_ok = self.api.post("/api/mascotas/", payload, format="json")
        self.assertEqual(resp_ok.status_code, status.HTTP_201_CREATED)

    def test_api_favoritos_duplicado_retorna_400_y_rn02(self):
        self.api.force_authenticate(user=self.adoptante1)
        resp1 = self.api.post(
            "/api/favoritos/", {"mascota": self.mascota_perro.id}, format="json"
        )
        self.assertEqual(resp1.status_code, status.HTTP_201_CREATED)

        resp_dup = self.api.post(
            "/api/favoritos/", {"mascota": self.mascota_perro.id}, format="json"
        )
        self.assertEqual(resp_dup.status_code, status.HTTP_400_BAD_REQUEST)

        # adoptante2 no ve favoritos de adoptante1
        self.api.force_authenticate(user=self.adoptante2)
        resp_list = self.api.get("/api/favoritos/")
        self.assertEqual(resp_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp_list.data), 0)
