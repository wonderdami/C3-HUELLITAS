# Refugio Huellitas (Certamen N°3)

Plataforma web desarrollada con **Django** y **Django REST Framework** para gestionar el catálogo de mascotas en adopción del Refugio Huellitas (Región de Valparaíso), integrando favoritos por usuario y consulta a APIs externas de razas (**The Dog API** y **The Cat API**).

## Requisitos

```bash
pip install -r requirements.txt
```

## Ejecución local

```bash
python manage.py migrate
python manage.py runserver
```

Para ejecutar las pruebas unitarias:

```bash
python manage.py test
```

## Endpoints principales

### Sitio Web
- `/` — Inicio
- `/catalogo/` — Catálogo público de mascotas (filtrable por especie)
- `/mascota/<id>/` — Detalle de la mascota + información de su raza desde API externa
- `/registro/` — Registro de usuario adoptante
- `/login/` y `/logout/` — Autenticación de usuarios
- `/mis-favoritos/` — Listado de mascotas favoritas del usuario autenticado
- `/gestion-mascotas/` — Panel de gestión (solo `is_staff=True`)
- `/admin/` — Django Admin

### API REST (DRF)
- `GET /api/especies/` — Listado de especies (público)
- `GET /api/mascotas/` y `GET /api/mascotas/<id>/` — Lectura pública de mascotas
- `POST /api/mascotas/`, `PUT/PATCH /api/mascotas/<id>/`, `DELETE /api/mascotas/<id>/` — CRUD solo para administradores (`is_staff=True`)
- `GET/POST/DELETE /api/favoritos/` — Favoritos del usuario autenticado (aislados por usuario según RN02)
