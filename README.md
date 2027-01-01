# BLINK Community (`seewa`)

Sitio web comunidad (fandom) de **BLACKPINK** construido con **Django + PostgreSQL + Tailwind CSS + HTMX + Alpine.js**.

* **Especificación técnica:** `PROJECT_SPEC_v2.md`
* **Guía visual y editorial:** `DESIGN_SYSTEM.md`
* **Documentación consolidada (features, stack, tamaños de imagen y operación):** `docs/DOCUMENTACION_PROYECTO.md`
* **API de ingesta n8n:** `docs/N8N_INGEST_API.md`
* **Guía de despliegue Home Lab → VPS y Cloudflare R2:** `docs/DEPLOY_HOMELAB_AND_R2.md`

---

## Inicio Rápido en Desarrollo Local

1. Copia el archivo de entorno y ajusta si lo deseas:
   ```bash
   cp .env.example .env
   ```
   > En desarrollo local, si comentas `DATABASE_URL` en `.env`, Django usará SQLite automáticamente.

2. Crea el entorno virtual e instala dependencias:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. Compila Tailwind CSS (usando Tailwind Standalone CLI en `.venv/Scripts/tailwindcss.exe`):
   ```bash
   tailwindcss -i assets/css/input.css -o static/css/output.css --minify
   ```

4. Aplica migraciones, siembra integrantes/eras iniciales y crea tu superusuario:
   ```bash
   python manage.py migrate
   python manage.py seed_members
   python manage.py createsuperuser
   ```

5. Inicia el servidor:
   ```bash
   python manage.py runserver
   ```
   * Sitio público: `http://127.0.0.1:8000/`
   * Panel Admin (`django-unfold`): `http://127.0.0.1:8000/backstage/` (configurable con `DJANGO_ADMIN_URL`)

---

## Despliegue con Docker (Home Lab / VPS)

1. Configura `.env` a partir de `.env.example` (con `DJANGO_DEBUG=False`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` y credenciales de PostgreSQL).
2. Levanta los contenedores:
   ```bash
   docker compose up -d --build
   ```
3. Copia `nginx.conf.example` en la carpeta `conf` de tu Nginx Reverse Proxy y ajusta dominio + certificados SSL.
4. Para activar **Cloudflare R2** al pasar a producción en VPS, basta con definir `USE_R2=True` y las variables `R2_*` en `.env` y reiniciar `seewa-web`.
