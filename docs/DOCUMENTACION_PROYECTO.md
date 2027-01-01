# Documentación Técnica y Editorial — BLINK Community (`seewa`)

> **Proyecto:** BLINK Community (`seewa`)  
> **Estado:** Fases 1 a 5 completadas  
> **Tipo:** Monolito web SSR (Server-Side Rendered) de comunidad fandom de BLACKPINK hecho por fans para fans.

---

## 1. Resumen de Características Desarrolladas

### 1.1. Identidad, Usuarios y Perfiles (`apps.accounts`)
- Modelo de usuario personalizado (`accounts.User` heredando de `AbstractUser`) con correo único, nombre visible, avatar optimizado a `WebP`, biografía, **Bias** (Jisoo, Jennie, Rosé, Lisa u **OT4**), **Era favorita** y **Puntos BLINK**.
- Autenticación completa con `django-allauth` (registro, inicio de sesión por correo o usuario, cierre de sesión y recuperación de contraseña), preparada para habilitar login social (Google/Discord) sin refactorizar.
- **Selector rápido de Bias con HTMX** desde el Home y el perfil, actualizando insignias (*badges*) y anillos de avatar con el color distintivo de cada integrante.
- **Sistema de Insignias Coleccionables (`Badge` / `UserBadge`)** desbloqueadas automáticamente al participar en encuestas, torneos y aprobar trivias.

### 1.2. Noticias, Blog Editorial y API n8n (`apps.editorial`)
- **Secciones separadas:** `NewsArticle` (noticias breves con fuente y marca `is_featured` para el Hero del Home) y `BlogPost` (artículos profundos con categorías, etiquetas y cálculo automático de tiempo de lectura).
- **Contenido en Markdown sanitizado:** Renderizado con `markdown` y limpieza estricta HTML del lado del servidor con `nh3` para prevenir XSS (`rel="noopener noreferrer nofollow"` automático en enlaces).
- **Panel editorial (`django-unfold`):** Acciones masivas (`Publicar` / `Pasar a borrador`), editor Markdown, asignación automática de autor y filtrado por estado, categoría e integrante.
- **API de Ingesta para n8n (`POST /api/v1/news/ingest/`):**
  - Construida con **Django Ninja**.
  - Autenticación mediante `X-API-Key` o `Authorization: Bearer <token>` contra `N8N_API_KEY` (`hmac.compare_digest`).
  - **Idempotencia por `source_url`**: devuelve `200 OK` sin duplicar registros si la URL ya existe.
  - **Descarga segura y tolerante a fallos de `featured_image_url`**: timeout corto (4 s conexión / 6 s lectura), bloqueo SSRF de IPs privadas/loopback, validación de MIME (`JPEG`/`PNG`/`WebP`) + Pillow, límite de 5 MB y conversión automática a `WebP`. Si la imagen falla, guarda el borrador sin romper el webhook y registra el aviso en logs.
  - Documentación completa y ejemplos `curl` en `docs/N8N_INGEST_API.md`.

### 1.3. Wiki Interactiva de BLACKPINK (`apps.wiki`)
- Biografía del grupo, fichas individuales de **Jisoo, Jennie, Rosé y Lisa** (biografía, datos curiosos, redes oficiales y **reproductor integrado de canciones + lista interactiva en la misma página** con Alpine.js para cambiar de video sin retroceder).
- **Línea de tiempo por Eras** con páginas de detalle por era.
- **Discografía interactiva:** Álbumes → lista de canciones → ficha de canción con letras, créditos, curiosidades, duración y reproductor YouTube tipo **fachada (*facade*)** (solo carga el `iframe` al hacer clic).
- Comandos idempotentes de sembrado inicial: `seed_members` y `seed_discography`.

### 1.4. Galería Multimedia Híbrida (`apps.media_hub`)
- Soporte híbrido para **imágenes subidas** (convertidas automáticamente a `WebP`), **imágenes externas por URL** y **videos embebidos** de YouTube, TikTok y Vimeo usando el patrón **fachada (*facade*)**.
- **Filtros dinámicos sin recarga con HTMX** por integrante, era, año y formato (`Fotos` / `Videos`).
- **Visor modal (Lightbox / Reproductor) con Alpine.js** y ficha individual con comentarios HTMX.

### 1.5. Comunidad, Comentarios y Modo Evento en Vivo (`apps.community`)
- **Comentarios reutilizables con HTMX** (`GenericForeignKey` sobre Noticias, Blog, Galería y Eventos en Vivo) con respuestas de 1 nivel, avatar `object-top` e insignia de Bias del autor.
- **Reportes y moderación:** Botón de reporte por motivo (único por usuario/comentario) y cola de moderación en `django-unfold` con estados `published`, `flagged` y `hidden`.
- **Modo "Evento en Vivo":**
  - Banner fino y **estrictamente condicional** en el Home con cuenta regresiva en Alpine.js (solo se renderiza si existe un `LiveEvent` activo en Backstage).
  - Página del evento con hilo de reacciones actualizado automáticamente cada 12 segundos mediante **HTMX polling** (sin WebSockets).

### 1.6. Mecánicas de Engagement (`apps.engagement`)
- **Encuestas Interactivas (HTMX):** Widget **"Encuesta de la Semana"** en el Home + historial en `/comunidad/encuestas/`, voto único por usuario y barras de porcentaje inmediatas.
- **Torneos Comunitarios de Canciones (*Song Battles*):** Brackets globales por rondas (8 o 16 canciones) con votación 1 vs. 1 vía HTMX y acción en Admin para cerrar ronda, avanzar ganadoras y coronar a la canción campeona.
- **Trivias y Quizzes:** Interfaz con barra de progreso en Alpine.js, calificación en servidor, suma de puntos BLINK (sin *farming* repetido) y desbloqueo automático de insignias en el perfil.
- Comando idempotente `seed_engagement` con datos iniciales listos.

### 1.7. Búsqueda Global, SEO Técnico y Seguridad (`apps.core`)
- **Búsqueda Global (`/buscar/`):** PostgreSQL **Full-Text Search** ponderado (`SearchVector` A/B/C, `SearchQuery` en español, `SearchRank`) sobre Noticias, Blog, Wiki (Integrantes, Eras, Álbumes, Canciones) y Galería, con fallback `icontains` para coincidencias parciales y desarrollo local.
- **SEO:** Open Graph y Twitter Cards dinámicos (con fallback `static/img/og-default.webp`), `<link rel="canonical">`, `sitemap.xml` dinámico y `robots.txt` dinámico.
- **Seguridad:**
  - Panel Admin oculto en ruta configurable (`DJANGO_ADMIN_URL`, por defecto `/backstage/`, nunca `/admin/`).
  - *Rate limiting* en caché compatible con Nginx/Cloudflare (`CF-Connecting-IP` / `X-Forwarded-For`) en auth (`POST`), comentarios, reportes, votos de encuestas/torneos, trivias y API n8n (`429`).
  - Campo *honeypot* anti-spam (`website_hp`) en formularios de comentarios.
  - Páginas de error `404.html` y `500.html` personalizadas y páginas legales (`/privacidad/`, `/terminos/`).

---

## 2. Stack Tecnológico Utilizado

| Capa | Tecnología | Versión / Detalle |
| :--- | :--- | :--- |
| **Lenguaje** | Python | `3.13` (imagen `python:3.13-slim`) |
| **Framework Web** | Django | `>=5.1,<5.3` (Monolito SSR) |
| **Base de Datos** | PostgreSQL | `16-alpine` (con Full-Text Search nativo) |
| **Autenticación** | `django-allauth` | `>=65.0,<66.0` |
| **Panel Admin** | `django-unfold` | `>=0.52,<1.0` (tema oscuro neón) |
| **Estilos CSS** | Tailwind CSS v4 | Compilado con **Tailwind Standalone CLI** en Docker *multi-stage* (sin Node.js en producción) |
| **Interactividad** | HTMX + Alpine.js + `django-htmx` | Micro-interacciones sin SPA |
| **Iconografía** | Lucide Icons | SVG inline vía template tag `{% lucide_icon %}` |
| **Markdown y XSS** | `markdown` + `nh3` | Sanitización HTML estricta en servidor |
| **API REST (n8n)** | `django-ninja` + `httpx` | Endpoint tipado JSON + descarga segura |
| **Imágenes** | Pillow | Conversión automática a **WebP (calidad 82%)** con corrección EXIF |
| **Almacenamiento** | Local Docker Volume / Cloudflare R2 | Conmutable con `USE_R2=True` vía `django-storages[s3]` |
| **Servidor App** | Gunicorn + WhiteNoise | Archivos estáticos comprimidos con manifiesto |
| **Contenedores** | Docker + Docker Compose | Servicios `seewa-web` y `seewa-db` detrás de Nginx Reverse Proxy |

---

## 3. Guía de Tamaños de Imágenes y Recortes (Editorial)

Todas las imágenes subidas desde el panel Backstage o descargadas vía n8n se convierten automáticamente a **WebP (calidad 82%)** con corrección de orientación EXIF.

| Sección / Elemento | Tamaño recomendado (px) | Aspect Ratio | Recorte CSS | Peso máx. subida / Objetivo WebP |
| :--- | :--- | :--- | :--- | :--- |
| **Hero Home (Noticia destacada)** | `1600 × 900` | `16:9` (`aspect-[16/9]`) | `object-cover object-center` | Máx. 5 MB / ≤ 220 KB |
| **Portada Noticia / Blog (detalle)** | `1280 × 720` | `16:9` (`aspect-video`) | `object-cover object-center` | Máx. 5 MB / ≤ 180 KB |
| **Miniatura Noticia / Blog (tarjetas)** | `640 × 360` | `16:9` (`aspect-video`) | `object-cover object-center` | Automático / ≤ 60 KB |
| **Avatar Integrante (Home / Wiki)** | `600 × 600` | `1:1` (`aspect-square`, circular) | **`object-cover object-top`** | Máx. 3 MB / ≤ 80 KB |
| **Portada Ficha Integrante (Wiki)** | `1600 × 600` | `16:6` (`aspect-[16/6]`) | **`object-cover object-top`** | Máx. 5 MB / ≤ 200 KB |
| **Portada de Álbum (Discografía)** | `800 × 800` | `1:1` (`aspect-square`) | `object-cover object-center` | Máx. 3 MB / ≤ 120 KB |
| **Banner de Era (Línea de tiempo)** | `1200 × 500` | `12:5` (`aspect-[12/5]`) | `object-cover object-center` | Máx. 4 MB / ≤ 160 KB |
| **Galería — Fotos** | Mín. `1200` lado largo | `4:3` en grid (original en modal) | **`object-cover object-top`** | Máx. 6 MB / ≤ 250 KB |
| **Galería — Videos (Miniatura Facade)** | `1280 × 720` | `16:9` (`aspect-video`) | `object-cover object-center` | Automática en YouTube o WebP ≤ 90 KB |
| **Avatar de Usuario** | `400 × 400` | `1:1` (`aspect-square`, circular) | **`object-cover object-top`** | Máx. 2 MB / ≤ 40 KB |
| **Open Graph / Redes Sociales** | `1200 × 630` | `1.91:1` | `object-cover object-center` | ≤ 180 KB (`static/img/og-default.webp`) |

> **Regla obligatoria para retratos:** Toda fotografía donde aparezcan Jisoo, Jennie, Rosé, Lisa o avatares de usuarios utiliza **`object-top`** para evitar cortar cabezas o rostros en tarjetas y pantallas móviles.

---

## 4. Identidad Visual y Tokens de Diseño (`Concert Neon`)

- **Fondo principal:** `#050505` / secundario `#0B0B0F`
- **Superficies / Tarjetas:** `#121216` (elevado `#18181F`) con borde `#262632`
- **Acento principal (CTA / activo):** `#FF007F` (rosa neón)
- **Acento secundario (tags / barras):** `#F4A7BB` / hover `#F9A8D4`
- **Tipografía:** *Space Grotesk* (títulos `font-display`) + *Plus Jakarta Sans* (cuerpo `font-sans`)
- **Colores de Bias:**
  - **Jisoo:** `#9B5DE5` · **Jennie:** `#F4A7BB` · **Rosé:** `#E2A0A0` · **Lisa:** `#FACC15` · **OT4:** `#FF007F`
- **Regla anti-saturación:** Contenedor `max-w-7xl mx-auto`, separación vertical generosa (`space-y-14 md:space-y-16`), tarjetas con `gap-6 lg:gap-8` y efecto *glow* neón reservado únicamente para Hero, CTA principal y *hover* de tarjetas clave.

---

## 5. Variables de Entorno Clave (`.env`)

| Variable | Propósito |
| :--- | :--- |
| `DJANGO_DEBUG` | `False` en Home Lab / producción |
| `DJANGO_SECRET_KEY` | Clave secreta única de producción |
| `DJANGO_ALLOWED_HOSTS` | Dominios/subdominios permitidos (incluir `seewa-web`) |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Orígenes HTTPS confiables (ej. `https://tu-dominio.com`) |
| `DJANGO_ADMIN_URL` | Ruta privada del panel Backstage (por defecto `backstage/`) |
| `DATABASE_URL` / `POSTGRES_*` | Conexión a PostgreSQL (`seewa-db:5432`) |
| `USE_R2` + `R2_*` | Interruptor `False` (volumen local) / `True` (Cloudflare R2 en VPS) |
| `N8N_API_KEY` | Llave secreta para `POST /api/v1/news/ingest/` |
| `RATE_LIMIT_ENABLED` | Activa/desactiva protección contra abuso (`True` por defecto) |
| `TURNSTILE_SITE_KEY` / `SECRET_KEY` | Opcional: Cloudflare Turnstile para VPS |

---

## 6. Puntos Operativos Importantes (Home Lab → VPS)

1. **Arranque automatizado (`docker/entrypoint.sh`):** Cada vez que inicia `seewa-web`, ejecuta automáticamente en orden: `migrate`, `seed_members`, `seed_discography`, `seed_engagement` y `collectstatic`. Todos los *seeds* son idempotentes (no duplican ni sobrescriben contenido editado).
2. **Nginx Reverse Proxy:** Configurar `client_max_body_size 15M;` y cabeceras `Host`, `X-Real-IP`, `X-Forwarded-For` y `X-Forwarded-Proto` apuntando a `http://seewa-web:8000` (en red Docker compartida `nginx-proxy_default`).
3. **Respaldos recomendados:** Hacer respaldo periódico del volumen de PostgreSQL (`pg_dump`) y, mientras `USE_R2=False`, del volumen `/app/media`.
4. **Migración a VPS con Cloudflare R2:** Consultar los pasos exactos en `docs/DEPLOY_HOMELAB_AND_R2.md`.
5. **Pruebas automatizadas:** El proyecto cuenta con **39 pruebas automatizadas** cubriendo todas las fases (auth/Bias, WebP, sanitización XSS, API n8n con idempotencia y tolerancia a fallos, comentarios HTMX, Wiki/Discografía, Galería HTMX, Búsqueda Global, Encuestas, Torneos, Trivias/Badges, Evento en Vivo, SEO `sitemap`/`robots` y *rate limiting*).
