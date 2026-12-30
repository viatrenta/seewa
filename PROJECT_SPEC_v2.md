# Especificación de Proyecto v2: BLINK Community (`seewa`)

> **Versión:** 2.0 (Especificación consolidada con acuerdos de arquitectura, UX, base de datos y fases de desarrollo)  
> **Nombre público:** `BLINK Community` (configurable mediante `SITE_NAME` en *settings* y *context processor*)  
> **Nombre técnico interno:** `seewa` (proyecto, repositorio, servicios y contenedores Docker)

---

## 1. Visión General

Desarrollar un sitio web tipo comunidad (*fandom / BLINK Hub*) hecho por fans para fans dedicado al grupo musical **BLACKPINK** (Jisoo, Jennie, Rosé y Lisa). El objetivo es ir más allá de un blog genérico, ofreciendo un espacio interactivo, con identidad propia y mecánicas de participación que motiven a los usuarios a regresar de forma recurrente.

El sitio combinará contenido editorial, noticias (con carga manual desde el inicio y soporte listo a futuro para automatización con n8n), una wiki interactiva del grupo, galería multimedia, búsqueda global y dinámicas de comunidad.

---

## 2. Stack Tecnológico Definido

El proyecto se construirá como un monolito moderno en Django, priorizando simplicidad, SEO nativo (SSR), bajo mantenimiento y rapidez de iteración:

* **Backend:** Python + Django (`CustomUser` desde la primera migración).
* **Autenticación:** `django-allauth` configurado inicialmente con correo/contraseña (verificación y recuperación incluidas), listo para habilitar login social (Google/Discord) sin refactorizaciones futuras.
* **Base de Datos:** PostgreSQL (incluyendo *Full-Text Search* nativo para el buscador global).
* **Frontend:** Django Templates + Tailwind CSS compilado en producción mediante **Tailwind CSS Standalone CLI** en un `Dockerfile` *multi-stage* (sin CDN y sin Node.js en la imagen final).
* **Interactividad puntual (sin SPA):**
  * **HTMX:** Micro-interacciones sin recarga completa (votar en encuestas, enviar comentarios, elegir Bias, filtrar galería, votar en torneos y *polling* ligero cada 10–15 s para el hilo de *Evento en Vivo*).
  * **Alpine.js:** Estado ligero en el cliente (modales de galería, menús desplegables, cuentas regresivas, interacción en trivias).
* **Contenido Enriquecido:** Markdown con editor amigable en Admin y sanitización HTML del lado del servidor (`nh3`) para prevenir XSS.
* **API de Ingesta (n8n a futuro):** Django Ninja para el endpoint REST JSON dedicado a recibir noticias automatizadas.
* **Panel de Administración:** Django Admin estilizado con `django-unfold` en ruta personalizada y segura (`DJANGO_ADMIN_URL`, por defecto `/backstage/`).
* **Almacenamiento Multimedia:**
  * Fase inicial (Home Lab): volumen local en Docker con optimización automática de imágenes a formato `WebP` (Pillow).
  * Preparado desde el inicio con `STORAGES` + `django-storages` (compatible con S3 / Cloudflare R2) controlado por variable de entorno (`USE_R2=False` por defecto), permitiendo migrar a R2 en el VPS solo configurando credenciales en `.env`.

---

## 3. Identidad Visual y Guía de Diseño (UI/UX)

El diseño seguirá el estilo **Concert Neon / Pop Vibrante (Versión Limpia y Espaciada)** basado en la propuesta visual (`website_propuesta.jpeg`): energía oscura y neón de BLACKPINK, priorizando la **respiración visual** y evitando que la página de inicio se sienta saturada o con elementos pegados.

### 3.1. Paleta de Colores (Tokens para Tailwind CSS)
* **Fondo principal:** `#050505` (negro puro) / `#0B0B0F` (negro carbón)
* **Superficies / Tarjetas:** `#121216` con bordes sutiles `#262632`
* **Acento principal (CTA, botones activos, bordes en hover):** `#FF007F` (rosa neón vibrante)
* **Acento secundario (detalles suaves, barras, tags):** `#F4A7BB` (rosa clásico BLACKPINK) / `#F9A8D4`
* **Texto principal:** `#F8F9FA`
* **Texto secundario / metadatos:** `#A1A1AA`

### 3.2. Colores de Acento por Integrante (Sistema de *Bias* y *Badges*)
Cada integrante (y la opción grupal) tendrá un color distintivo para insignias de perfil y comentarios:
* **Jisoo:** `#9B5DE5` (púrpura real)
* **Jennie:** `#F4A7BB` (rosa clásico)
* **Rosé:** `#E2A0A0` (oro rosa / champagne)
* **Lisa:** `#FACC15` (amarillo eléctrico)
* **OT4 (Todas):** `#FF007F` (rosa neón / degradado BLACKPINK)

### 3.3. Tipografía, Navegación y Reglas Anti-Saturación
* **Títulos:** Geométrica moderna y de impacto (*Space Grotesk* o *Montserrat ExtraBold*).
* **Cuerpo de texto:** Alta legibilidad (*Plus Jakarta Sans* o *Inter*).
* **Reglas estrictas de espaciado (especialmente en el Home):**
  * Contenedor centrado de ancho controlado (`max-w-7xl mx-auto px-6`).
  * Separación generosa entre bloques principales (`py-12` a `py-16`, `space-y-14` a `space-y-16`) y entre tarjetas (`gap-6` a `gap-8`, padding interno amplio `p-6`).
  * Efecto *glow* neón en rosa (`shadow-[0_0_20px_rgba(255,0,127,0.25)]`) reservado **únicamente** para elementos destacados (Hero, botón CTA principal y *hover* de tarjetas clave).
  * El banner de *Evento en Vivo* será una barra fina y **estrictamente condicional**: solo se renderiza cuando exista un evento activo en el Admin.
* **Header y estados de sesión:**
  * Navegación principal: `Inicio`, `Noticias`, `Blog`, `Galería`, `Wiki` (acceso a Integrantes, Discografía y Eras) y `Comunidad` (Encuestas, Torneos, Trivias, Eventos).
  * Buscador global integrado en el header.
  * Controles de cuenta **excluyentes**: visitantes ven `Iniciar sesión` y `Unirse al Fandom`; usuarios autenticados ven su avatar, *badge* de Bias y menú de perfil.
* **Copy y aviso legal:** Evitar denominar el sitio como "Comunidad Oficial". Usar *"Comunidad de fans hecha por fans para fans"* e incluir un aviso legal de *fan-site* no afiliado a YG Entertainment, además de páginas de Privacidad y Términos.

---

## 4. Alcance Funcional y Secciones

### 4.1. Home (Hub Dinámico y Espaciado)
* Banner condicional de cuenta regresiva (solo si hay un *Evento en Vivo* activo).
* Bloque destacado (Hero) con la noticia más reciente marcada como destacada.
* Bloque de integrantes (**"Elige tu Bias"**): clic en foto/nombre lleva a la ficha de la Wiki; botón `Elegir como Bias` actualiza el Bias vía HTMX (o invita a registrarse si es visitante). Opción **OT4** disponible en el perfil/selector.
* Bloque combinado (2/3 izquierda + 1/3 derecha): **Destacados de la Comunidad** (Noticias y Blog reciente) junto a la **Encuesta de la Semana** (votable con HTMX).
* Vista previa de **Galería Multimedia** (últimas imágenes/videos agregados).

### 4.2. Noticias (Separado del Blog)
* Contenido informativo, breve y frecuente (lanzamientos, giras, entrevistas, apariciones).
* **Prioridad actual:** flujo cómodo de captura manual desde el panel `django-unfold`.
* **Preparado a futuro:** recepción automatizada vía endpoint REST para **n8n**.
* Estados de publicación: `draft` (borrador para revisión) y `published` (publicado).

### 4.3. Blog (Contenido Editorial)
* Artículos profundos y originales: análisis de letras, teorías de MVs, crónicas de conciertos, rankings y opiniones.
* Soporte para categorías, etiquetas, tiempo de lectura estimado y formato Markdown sanitizado.

### 4.4. Wiki Interactiva de BLACKPINK
Estructura relacional (no páginas estáticas aisladas):
* **Biografía del grupo** y línea de tiempo visual dividida por **Eras**.
* **Fichas de integrantes (Jisoo, Jennie, Rosé, Lisa):** biografía individual, rol, datos curiosos, foto y enlaces a redes oficiales.
* **Discografía interactiva:** Álbumes → lista de canciones → letras, créditos, curiosidades y enlace a MV.

### 4.5. Galería Multimedia (Imágenes y Videos)
* **Imágenes (Híbrido):**
  * Subida de imágenes propias optimizadas automáticamente a `WebP` y servidas con *lazy loading*.
  * Soporte para imágenes externas mediante URL.
* **Videos (Solo embebidos):**
  * Integración con YouTube, TikTok y Vimeo usando el patrón **fachada (*facade*)**: mostrar miniatura estática y cargar el `iframe` real solo al hacer clic (o dentro de un modal Alpine.js).
* **Organización:** Etiquetado y filtrado dinámico con HTMX por **integrante, año y era**.

### 4.6. Búsqueda Global
* Buscador accesible desde el header impulsado por **PostgreSQL Full-Text Search** sobre Noticias, Blog, Wiki (integrantes/álbumes/canciones) y Galería.

### 4.7. Usuarios, Perfiles y Comentarios
* Registro e inicio de sesión con correo/contraseña (`django-allauth`).
* **Regla de participación:** Solo usuarios registrados y autenticados pueden comentar, votar en encuestas, participar en torneos y guardar progreso/puntos en trivias.
* **Comentarios (HTMX):** Disponibles en Noticias, Blog, Galería y Eventos en Vivo, mostrando el *badge* del Bias del autor.
* **Moderación:** Reporte de comentarios por usuarios y cola de moderación en `django-unfold` (estados `published`, `flagged`, `hidden`).

---

## 5. Características Diferenciadoras (Engagement)

1. **Identidad de Fan (Perfil y Badges):**
   * Selección de **Bias** (Jisoo, Jennie, Rosé, Lisa u **OT4**) y **Era favorita**.
   * Insignia (*badge*) visual con el color del Bias junto al nombre en comentarios y perfil, más insignias coleccionables por participación.
2. **Encuestas Interactivas:**
   * Creables desde el panel con votación en tiempo real vía HTMX y barras de porcentaje inmediatas.
3. **Torneos de Canciones (*Song Battles / Brackets Comunitarios*):**
   * **Formato definido:** Torneos **comunitarios por rondas globales** (8 o 16 canciones compitiendo 1 vs. 1) con fechas de inicio y cierre por fase. Toda la comunidad vota en las llaves activas de la ronda actual hasta coronar una canción ganadora global.
4. **Trivias y Quizzes:**
   * Cuestionarios rápidos sobre el grupo y su discografía que otorgan puntos e insignias coleccionables en el perfil del usuario.
5. **Modo "Evento en Vivo":**
   * Cuenta regresiva configurable en el Home (Alpine.js) para estrenos, conciertos o aniversarios.
   * Página del evento con hilo de comentarios destacado y actualización automática ligera mediante **HTMX polling** (sin WebSockets).

---

## 6. Integración con n8n (Preparada a Futuro)

Aunque en la etapa inicial las noticias se cargarán manualmente, el sistema dejará listo y documentado un endpoint REST privado para futuras automatizaciones con n8n:

* **Endpoint:** `POST /api/v1/news/ingest/`
* **Seguridad:** Autenticación mediante `X-API-Key` o `Bearer Token` en headers (configurable por variable de entorno).
* **Datos esperados (JSON):** Título, contenido/cuerpo, resumen, URL de la fuente original (`source_url`), URL de imagen destacada (`featured_image_url`), fecha original y estado deseado (`draft` por defecto, con opción a `published`).
* **Idempotencia (Crítico):** `source_url` único en base de datos. Si llega una URL ya existente, el endpoint responde adecuadamente sin duplicar registros.
* **Descarga tolerante a fallos de imagen destacada:**
  * Descarga automática de `featured_image_url` con **timeout corto** (ej. 5–8 s).
  * Validación estricta de tipo MIME (`image/jpeg`, `image/png`, `image/webp`) y tamaño máximo (ej. 5 MB).
  * Conversión automática a `WebP` y guardado en el almacenamiento configurado (`STORAGES`).
  * **Tolerancia a fallos:** Si la descarga o validación falla, se registra el aviso en logs pero **se guarda igualmente el borrador de la noticia sin imagen** para no romper el webhook.
* **Documentación:** Se incluirá un ejemplo de payload JSON y comando `curl` para facilitar la conexión futura con n8n.

---

## 7. Arquitectura de Apps de Django

```text
config/                 # settings (base/dev/prod), urls, wsgi, router de API (Django Ninja)
apps/
├── core/               # Home, búsqueda global, páginas legales, templates base, context processors
├── accounts/           # CustomUser, perfiles, Bias/OT4, Era favorita, Badges y auth (allauth)
├── wiki/               # Integrantes, Eras (línea de tiempo), Álbumes y Canciones
├── editorial/          # Noticias (NewsArticle + API n8n) y Blog (BlogPost), categorías y tags
├── media_hub/          # Galería híbrida (imágenes WebP / URL externa / videos con facade) y filtros HTMX
├── community/          # Comentarios con HTMX, reportes/moderación y Modo Evento en Vivo
└── engagement/         # Encuestas, Torneos comunitarios por rondas y Trivias/Quizzes
```

---

## 8. Diseño de Base de Datos (PostgreSQL)

* **`accounts`**
  * `User` (`AbstractUser`): `email` (único), `display_name`, `avatar` (WebP), `bio`, `bias` (FK `wiki.Member`, nullable), `is_ot4` (bool), `favorite_era` (FK `wiki.Era`, nullable), `points` (int).
  * `Badge` (`name`, `slug`, `description`, `icon`, `color_hex`, `criteria_type`) y `UserBadge` (`user`, `badge`, `awarded_at`, único `user + badge`).
* **`wiki`**
  * `Era`: `name`, `slug`, `year_start`, `year_end`, `description`, `cover_image`, `accent_color`, `order`.
  * `Member`: `stage_name`, `full_name`, `slug`, `role`, `birth_date`, `bio`, `fun_facts` (JSON), `accent_color`, `avatar`, `cover_image`, `social_links` (JSON), `order`.
  * `Album`: `title`, `slug`, `album_type`, `release_date`, `era` (FK), `cover_image`, `description`.
  * `Song`: `title`, `slug`, `album` (FK), `track_number`, `duration_seconds`, `lyrics`, `credits`, `trivia`, `youtube_url`, `members` (M2M).
* **`editorial`**
  * `Category` (`name`, `slug`, `kind`: `news`/`blog`) y `Tag` (`name`, `slug`).
  * `NewsArticle`: `title`, `slug`, `summary`, `body`, `featured_image` (WebP), `source_name`, `source_url` (`unique=True, null=True, blank=True`), `status` (`draft`/`published`), `is_featured` (Hero), `published_at`, `original_published_at`, `author` (FK nullable), `tags` (M2M), `related_members` (M2M).
  * `BlogPost`: `title`, `slug`, `excerpt`, `body` (Markdown), `cover_image` (WebP), `category` (FK), `tags` (M2M), `related_members` (M2M), `author` (FK), `status`, `is_featured`, `reading_time_minutes`, `published_at`.
* **`media_hub`**
  * `MediaItem`: `title`, `slug`, `media_type` (`image_upload`, `image_url`, `video_embed`), `image_file` (WebP), `external_url`, `embed_provider` (`youtube`, `tiktok`, `vimeo`), `embed_id`, `thumbnail` (para *facade*), `caption`, `year`, `era` (FK nullable), `members` (M2M), `uploaded_by` (FK), `created_at`.
* **`community`**
  * `Comment`: `user` (FK), `body`, relación genérica (`ContentType` + `object_id` para Noticias, Blog, Galería y Eventos en Vivo), `parent` (FK self nullable), `status` (`published`, `flagged`, `hidden`), `created_at`.
  * `CommentReport`: `comment`, `reporter`, `reason`, `status` (`pending`, `reviewed`, `dismissed`), `created_at` (único `comment + reporter`).
  * `LiveEvent`: `title`, `slug`, `description`, `event_type`, `starts_at`, `ends_at`, `is_active`, `banner_cta_text`, `stream_or_info_url`.
* **`engagement`**
  * `Poll`, `PollOption`, `PollVote` (único `poll + user`).
  * `Tournament` (`title`, `slug`, `description`, `size`, `status`: `draft`/`active`/`finished`), `TournamentRound` (`tournament`, `round_number`, `name`, `starts_at`, `ends_at`, `is_closed`), `TournamentMatchup` (`round`, `match_order`, `song_a`, `song_b`, `winner`), `TournamentVote` (`matchup`, `user`, `selected_song`, único `matchup + user`).
  * `Quiz`, `QuizQuestion`, `QuizChoice`, `QuizAttempt` (`quiz`, `user`, `score`, `total_questions`, `completed_at`).

---

## 9. Infraestructura, Despliegue y Seguridad (Home Lab → VPS)

* **Flujo de despliegue:** Versionado en GitHub, despliegue inicial en **Home Lab con Docker** detrás de un Nginx Reverse Proxy existente (subdominio en Cloudflare), y migración posterior a un **VPS** con dominio propio en Cloudflare.
* **Contenerización (`seewa`):**
  * `Dockerfile` *multi-stage* (compilación de Tailwind CSS + Python/Django + Gunicorn + WhiteNoise).
  * `docker-compose.yml` con servicios `seewa-web` y `seewa-db` (PostgreSQL) y volúmenes persistentes para base de datos y archivos multimedia locales.
  * `nginx.conf.example` listo para el Reverse Proxy del Home Lab (`proxy_pass`, `X-Forwarded-For`, `X-Forwarded-Proto`, `client_max_body_size` adecuado para subida de imágenes).
* **Almacenamiento conmutable:** `USE_R2=False` usa volumen local en Docker; `USE_R2=True` activa `django-storages` apuntando al bucket de Cloudflare R2 sin cambios de código.
* **Seguridad y SEO:**
  * `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`, `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` desde `.env`.
  * Ruta del Admin configurable vía `DJANGO_ADMIN_URL` (por defecto `/backstage/`, nunca `/admin/` ni `/administracion/`).
  * *Rate limiting* en auth, comentarios, votos y API de ingesta; protección anti-spam (*honeypot* / Cloudflare Turnstile opcional).
  * Open Graph / Twitter Cards dinámicos, `sitemap.xml` y `robots.txt`.
  * `.gitignore` completo y `.env.example` documentado (sin secretos en el repositorio).

---

## 10. Exclusiones y Restricciones (Out of Scope)

* **NO incluir reproductor persistente de Spotify** ni reproducción continua entre páginas.
* **NO usar frameworks SPA pesados** (React, Vue, Angular, Next.js). Todo el renderizado es SSR con Django + Tailwind + HTMX + Alpine.js.

---

## 11. Plan de Desarrollo por Fases

### Fase 1: Infraestructura, Diseño Base y Usuarios
* Setup de repositorio, `.gitignore`, `.env.example`, `Dockerfile` *multi-stage*, `docker-compose.yml` y `nginx.conf.example`.
* Configuración de Django, PostgreSQL, `STORAGES` con interruptor `USE_R2=False`, `SITE_NAME="BLINK Community"` y `django-unfold` en `DJANGO_ADMIN_URL`.
* Sistema de diseño *Concert Neon* (con espaciado amplio), header con estados excluyentes, buscador y footer con aviso legal de *fan-site*.
* App `accounts` (`CustomUser`, `django-allauth`, perfil, selección de Bias/OT4) + datos iniciales de las 4 integrantes para el bloque *"Elige tu Bias"* en el Home.
* **Verificación:** Entorno Docker operativo, registro/login funcional, Admin personalizado y Home base limpio y espaciado.

### Fase 2: Noticias, Blog, API n8n (a futuro) y Comentarios
* App `editorial`: Noticias y Blog separados, editor Markdown sanitizado, optimización automática de imágenes a WebP y gestión cómoda en `django-unfold`.
* Endpoint `POST /api/v1/news/ingest/` (Django Ninja) con `API Key`/`Bearer Token`, idempotencia por `source_url`, descarga segura a WebP tolerante a fallos y documentación de ejemplo.
* App `community`: comentarios vía HTMX con *badge* de Bias + reportes y moderación en Admin.
* Conexión del Hero y *"Destacados de la Comunidad"* en el Home.
* **Verificación:** Publicación manual de noticias/blog, pruebas del endpoint de ingesta (duplicados y fallo de imagen) y comentarios en tiempo real.

### Fase 3: Wiki Interactiva, Galería Multimedia y Búsqueda Global
* Completar `wiki`: biografía, línea de tiempo por Eras, fichas de integrantes y discografía interactiva (Álbumes → Canciones → letras/créditos/curiosidades).
* App `media_hub`: galería híbrida (subida local WebP, URLs externas, videos con patrón *facade* y modal Alpine.js) + filtros HTMX por integrante, año y era.
* Búsqueda global con PostgreSQL Full-Text Search conectada al header.
* **Verificación:** Wiki navegable, galería filtrable sin recargas y buscador funcional.

### Fase 4: Mecánicas de Engagement y Modo Evento en Vivo
* **Encuestas interactivas** con HTMX (widget en Home + histórico en `/comunidad/`).
* **Torneos comunitarios de canciones** por rondas globales con fechas de inicio/cierre, vista de llaves y avance de ganadoras.
* **Trivias y Quizzes** con puntuación y desbloqueo automático de *badges* en el perfil.
* **Modo Evento en Vivo**: banner condicional de cuenta regresiva en el Home (Alpine.js) + página del evento con hilo de reacciones vía HTMX *polling*.
* **Verificación:** Todas las mecánicas operativas y reflejadas en el perfil del usuario.

### Fase 5: Pulido, SEO, Seguridad y Despliegue (Home Lab → VPS)
* SEO técnico (Open Graph, Twitter Cards, `sitemap.xml`, `robots.txt`) y páginas legales.
* *Rate limiting*, protección anti-spam, optimización de consultas ORM y pruebas automatizadas críticas (ingesta, votos únicos, permisos).
* Validación del despliegue detrás del Nginx del Home Lab y guía de activación de `USE_R2=True` para el paso a VPS.
