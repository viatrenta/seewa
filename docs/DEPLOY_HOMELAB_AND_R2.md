# Guía de Despliegue: Home Lab → VPS y Activación de Cloudflare R2 (`seewa`)

Esta guía cubre la operación en tu **Home Lab con Docker** y el paso posterior a un **VPS de producción** con dominio propio y almacenamiento multimedia en **Cloudflare R2** (`USE_R2=True`).

---

## 1. Validación en Home Lab (Docker + Nginx Reverse Proxy)

Asegúrate de que en tu `.env` del Home Lab estén configuradas correctamente estas variables:

```env
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=<clave-aleatoria-de-64-caracteres>
DJANGO_ALLOWED_HOSTS=tu-subdominio.tudominio.com,seewa-web
DJANGO_CSRF_TRUSTED_ORIGINS=https://tu-subdominio.tudominio.com
DJANGO_ADMIN_URL=backstage/
USE_R2=False
N8N_API_KEY=<tu-api-key-secreta>
RATE_LIMIT_ENABLED=True
```

### Checklist de verificación post-despliegue
1. `https://tu-subdominio.tudominio.com/` carga con estilos compilados y sin errores de consola.
2. `https://tu-subdominio.tudominio.com/sitemap.xml` devuelve XML válido con Noticias, Blog, Wiki, Galería y Comunidad.
3. `https://tu-subdominio.tudominio.com/robots.txt` bloquea `/backstage/`, `/api/`, `/cuentas/` y enlaza a `sitemap.xml`.
4. `https://tu-subdominio.tudominio.com/admin/` devuelve `404` y `https://tu-subdominio.tudominio.com/backstage/` abre el login de `django-unfold`.
5. `client_max_body_size 15M;` está presente en tu configuración de Nginx para evitar errores `413` al subir portadas o fotos a la galería.

---

## 2. Migración de Base de Datos y Medios hacia un VPS

### A. Exportar PostgreSQL desde el Home Lab
```bash
docker compose exec -T seewa-db pg_dump -U seewa_user -d seewa_db > seewa_backup.sql
```

### B. Restaurar PostgreSQL en el VPS
```bash
docker compose up -d seewa-db
cat seewa_backup.sql | docker compose exec -T seewa-db psql -U seewa_user -d seewa_db
```

---

## 3. Activar Cloudflare R2 (`USE_R2=True`) sin cambios de código

El proyecto ya tiene configurado `django-storages[s3]` en `config/settings.py`. Para migrar los archivos multimedia (`/media/`) del volumen local de Docker a Cloudflare R2:

### Paso 1: Crear bucket y credenciales en Cloudflare R2
1. En el dashboard de Cloudflare → **R2 Object Storage**, crea un bucket (ej. `seewa-media`).
2. Habilita un **Custom Domain** público en el bucket (ej. `media.tudominio.com`) para que las imágenes WebP se sirvan a través de la CDN de Cloudflare con caché global.
3. Genera un **R2 API Token** con permisos *Object Read & Write* sobre ese bucket y anota:
   - `Access Key ID`
   - `Secret Access Key`
   - `Endpoint URL` (`https://<ACCOUNT_ID>.r2.cloudflarestorage.com`)

### Paso 2: Subir los archivos existentes de `/app/media` al bucket R2 (opcional si ya cargaste fotos en el Home Lab)
Puedes usar `rclone` o `aws cli` apuntando al endpoint de R2:
```bash
# Extraer carpeta media del volumen Docker del Home Lab
docker cp seewa-web:/app/media ./media_backup

# Subir al bucket R2 conservando rutas (ej. con rclone configurado como 'r2')
rclone copy ./media_backup r2:seewa-media --progress
```

### Paso 3: Activar en el `.env` del VPS
```env
USE_R2=True
R2_ACCESS_KEY_ID=<tu-access-key-id>
R2_SECRET_ACCESS_KEY=<tu-secret-access-key>
R2_BUCKET_NAME=seewa-media
R2_ENDPOINT_URL=https://<ACCOUNT_ID>.r2.cloudflarestorage.com
R2_CUSTOM_DOMAIN=media.tudominio.com
```

### Paso 4: Reiniciar el contenedor en el VPS
```bash
docker compose up -d --force-recreate seewa-web
```
A partir de ese momento, todas las imágenes nuevas (avatares, portadas de Noticias/Blog, ingesta n8n, Wiki y Galería) se optimizarán automáticamente a `WebP` y se guardarán directamente en Cloudflare R2.
