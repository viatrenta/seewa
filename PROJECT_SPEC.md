# Especificación de Proyecto: Sitio Web Comunidad (Fandom) de BLACKPINK

## 1. Visión General

Desarrollar un sitio web tipo comunidad (fandom / BLINK Hub) dedicado al grupo musical **BLACKPINK** (Jisoo, Jennie, Rosé y Lisa). El objetivo es ir más allá de un blog genérico, ofreciendo un espacio interactivo, con identidad propia y mecánicas de participación que motiven a los usuarios a regresar de forma recurrente.

El sitio combinará contenido editorial, noticias automatizadas, una wiki interactiva del grupo, galería multimedia y dinámicas de comunidad.

## 2. Stack Tecnológico Definido

El proyecto debe construirse como un monolito moderno en Django, priorizando simplicidad, SEO nativo (SSR), bajo mantenimiento y rapidez de iteración:

* **Backend:** Python + Django
* **Base de Datos:** PostgreSQL
* **Frontend:** Django Templates + Tailwind CSS
* **Interactividad puntual (sin SPA):**
  * **HTMX:** Usado únicamente para micro-interacciones sin recarga completa de página (votar en encuestas, enviar comentarios, filtrar galería, avanzar en torneos de canciones).
  * **Alpine.js:** Para estado ligero en el cliente (modales de galería, menús desplegables, cuentas regresivas, interacción en trivias).
* **API de Ingesta (n8n):** Django Ninja (o vista REST JSON dedicada) para recibir noticias automatizadas.
* **Panel de Administración:** Django Admin (se recomienda mejorar su UI con `django-unfold` o similar) para gestionar borradores de n8n, moderar comentarios, crear encuestas y administrar contenido.
* **Almacenamiento Multimedia:** `django-storages` configurado para almacenamiento compatible con S3 (ej. Cloudflare R2) o almacenamiento local en volumen Docker en etapa inicial, con conversión/optimización automática a formato `WebP`.

## 3. Identidad Visual y Guía de Diseño (UI/UX)

El diseño seguirá el estilo **Concert Neon / Pop Vibrante (Versión Limpia y Espaciada)**: mantiene la energía oscura y neón de BLACKPINK, pero **evitando la saturación visual** mediante un uso generoso de espacio negativo (*whitespace*), márgenes amplios y jerarquía clara.

### 3.1. Paleta de Colores (Tokens para Tailwind CSS)
* **Fondo principal:** `#050505` (negro puro) / `#0B0B0F` (negro carbón)
* **Superficies / Tarjetas:** `#121216` con bordes sutiles `#262632`
* **Acento principal (CTA, botones activos, bordes en hover):** `#FF007F` (rosa neón vibrante)
* **Acento secundario (detalles suaves, barras, tags):** `#F4A7BB` (rosa clásico BLACKPINK) / `#F9A8D4`
* **Texto principal:** `#F8F9FA`
* **Texto secundario / metadatos:** `#A1A1AA`

### 3.2. Colores de Acento por Integrante (Sistema de *Bias* y *Badges*)
Cada integrante tendrá un color distintivo para las insignias de perfil y comentarios:
* **Jisoo:** `#9B5DE5` (púrpura real)
* **Jennie:** `#F4A7BB` (rosa clásico)
* **Rosé:** `#E2A0A0` (oro rosa / champagne)
* **Lisa:** `#FACC15` (amarillo eléctrico)

### 3.3. Tipografía y Reglas de Espaciado
* **Títulos:** Geométrica moderna y de impacto (*Space Grotesk* o *Montserrat ExtraBold*).
* **Cuerpo de texto:** Alta legibilidad (*Plus Jakarta Sans* o *Inter*).
* **Regla anti-saturación:**
  * Usar contenedores centrados con ancho máximo controlado (`max-w-7xl mx-auto px-6`).
  * Separación generosa entre secciones (`py-12` a `py-16`) y entre tarjetas (`gap-6` o `gap-8`).
  * Efecto *glow* neón en rosa (`shadow-[0_0_20px_rgba(255,0,127,0.25)]`) reservado **únicamente** para elementos destacados (Hero, botón principal y estado *hover* de tarjetas clave), nunca en toda la pantalla a la vez.

## 4. Alcance Funcional y Secciones

### 4.1. Home (Hub Dinámico)
Portada interactiva limpia y espaciada que agrupa lo más relevante del sitio:
* Bloque destacado (Hero) con la noticia más reciente.
* Bloque de integrantes ("Elige tu Bias") con acceso rápido a sus fichas.
* Destacados de Noticias y Blog reciente.
* Encuesta activa de la semana (votable directamente desde el Home con HTMX).
* Vista previa de las últimas imágenes/videos agregados.
* Banner de cuenta regresiva cuando exista un evento próximo (estreno, concierto, aniversario).

### 4.2. Noticias (Separado del Blog)
* Contenido informativo, breve y frecuente (lanzamientos, giras, entrevistas, apariciones).
* Alimentado de forma manual desde el panel o de forma automatizada vía **n8n**.
* Soporte para estados de publicación: `draft` (borrador para revisión) y `published` (publicado).

### 4.3. Blog (Contenido Editorial)
* Artículos profundos y originales: análisis de letras, teorías de videos musicales, crónicas de conciertos, rankings y opiniones.
* Soporte para categorías, etiquetas y formato enriquecido (Markdown o editor WYSIWYG).

### 4.4. Información (Wiki Interactiva de BLACKPINK)
Estructura relacional (no solo páginas de texto estático):
* **Biografía del grupo** y línea de tiempo visual dividida por "eras" o álbumes.
* **Fichas de integrantes (Jisoo, Jennie, Rosé, Lisa):** Biografía individual, rol, datos curiosos, foto y enlaces a redes oficiales.
* **Discografía interactiva:** Álbumes → lista de canciones → letras, créditos y curiosidades.

### 4.5. Multimedia (Imágenes y Videos)
* **Imágenes (Híbrido):**
  * Subida de imágenes propias (optimizadas automáticamente a `WebP` y servidas con *lazy loading*).
  * Soporte para imágenes externas/embebidas mediante URL.
* **Videos (Solo embebidos):**
  * Integración con plataformas externas (YouTube, TikTok, Vimeo).
  * Implementar patrón de **fachada (*facade*)**: mostrar la miniatura estática y cargar el `iframe` real solo cuando el usuario hace clic, para proteger el rendimiento.
* **Organización:** Todo el contenido multimedia debe poder etiquetarse y filtrarse por **integrante, año y era** (filtrado dinámico con HTMX).

### 4.6. Usuarios, Perfiles y Comentarios
* Registro e inicio de sesión con correo/contraseña (contemplar facilidad para agregar login social como Google/Discord).
* **Regla de participación:** Solo usuarios registrados y autenticados pueden comentar, votar en encuestas, participar en torneos y guardar progreso en trivias.
* **Moderación:** Sistema básico de reportes de comentarios y herramientas de moderación desde el panel.

## 5. Características Diferenciadoras (Engagement)

Para diferenciarse de un blog tradicional, el sitio incluirá las siguientes mecánicas:

1. **Identidad de Fan (Perfil y Badges):**
   * El usuario puede elegir su **integrante favorita (Bias)** o **era favorita** en su perfil.
   * Mostrar una insignia (*badge*) visual con el color de su Bias junto a su nombre en los comentarios y perfil.
2. **Encuestas Interactivas:**
   * Encuestas creables desde el panel con votación en tiempo real (vía HTMX) y visualización inmediata de porcentajes/resultados.
3. **Torneos de Canciones (*Song Battles / Brackets*):**
   * Dinámicas eliminatorias (ej. 8 o 16 canciones compitiendo 1 vs. 1 por rondas) donde el fandom vota hasta elegir una ganadora.
4. **Trivias y Quizzes:**
   * Cuestionarios rápidos sobre el grupo/canciones que otorgan puntos o insignias coleccionables en el perfil del usuario.
5. **Modo "Evento en Vivo":**
   * Cuenta regresiva configurable en el Home para estrenos o conciertos.
   * Hilo de comentarios destacado para que la comunidad reaccione junta durante el evento.

## 6. Integración con n8n (Automatización de Noticias)

El sitio debe exponer un endpoint REST privado para recibir noticias procesadas externamente por n8n (búsqueda de noticias + traducción al español con IA):

* **Endpoint sugerido:** `POST /api/v1/news/ingest/`
* **Seguridad:** Autenticación mediante `API Key` o `Bearer Token` en los headers (configurable por variable de entorno).
* **Datos esperados (JSON):** Título, contenido/cuerpo, resumen, URL de la fuente original (`source_url`), URL de imagen destacada, fecha original y estado deseado (`draft` por defecto, con opción a `published`).
* **Idempotencia (Requisito crítico):** Validar que `source_url` sea único en la base de datos. Si n8n envía una noticia cuya URL original ya existe, el endpoint debe ignorarla o responder adecuadamente sin crear duplicados.

## 7. Infraestructura, Despliegue y Seguridad (Home Lab + Docker)

El proyecto se versionará en un **repositorio de GitHub** y se desplegará en un **Home Lab basado en Docker** que ya cuenta con un contenedor **Nginx** actuando como Reverse Proxy (con carpeta `conf` para subdominios y certificados SSL).
El dominio personal para desarrollo se tiene en cloudflare, con este se creara el subdominio para el proyecto. Al finalizar este desarrollo se pasara a un VPS con un nuevo dominio, que se pretente tambien se tenga en cloudflare.

* **Contenerización:**
  * Incluir `Dockerfile` optimizado para producción (Django + Gunicorn + WhiteNoise para archivos estáticos) y `docker-compose.yml` (servicios `web` y `db` con PostgreSQL y volúmenes persistentes).
  * Preparar la red de Docker para conectarse de forma limpia al Nginx existente en el Home Lab (o exponer un puerto interno configurable).
  * Incluir un archivo de ejemplo `nginx.conf.example` para colocar en la carpeta `conf` del Nginx del Home Lab (proxy pass, headers `X-Forwarded-For`, `X-Forwarded-Proto`, y soporte para subida de imágenes).
* **Configuración Proxy/SSL en Django:**
  * Configurar `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`, `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` leídos desde variables de entorno.
* **Seguridad del Panel de Administración (Ruta Personalizada):**
  * **NO usar `/admin/` ni `/administracion/`.**
  * La ruta del panel de Django Admin debe ser temática y configurable mediante variable de entorno (`DJANGO_ADMIN_URL`), usando por defecto una ruta como `/backstage/` (o `/soundcheck/`).
* **Buenas Prácticas de Repositorio (GitHub):**
  * Incluir `.gitignore` completo para Python/Django/Docker y un archivo `.env.example` documentado con todas las variables requeridas (sin subir nunca secretos reales).

## 8. Exclusiones y Restricciones (Out of Scope)

* **NO incluir reproductor persistente de Spotify:** Se descarta la reproducción continua entre páginas para evitar complejidad de SPA. La navegación será tradicional (SSR).
* **NO usar frameworks SPA pesados:** Evitar React, Vue, Angular o Next.js. Mantener todo el renderizado en Django + Tailwind + HTMX + Alpine.js.

## 9. Instrucciones para Antigravity (Primeros Pasos)

Antes de comenzar a escribir código masivo, utiliza esta especificación para proponer y validar conmigo lo siguiente:

1. **Arquitectura de Apps de Django:** Cómo dividir el proyecto de forma modular y escalable.
2. **Diseño de Base de Datos:** Propuesta de modelos, campos clave y relaciones en PostgreSQL.
3. **Plan de Desarrollo por Fases Cortas:** Dividir la implementación en hitos incrementales y probables (ej. Fase 1: Setup Docker + Base + Usuarios + Home; Fase 2: Noticias + Blog + Endpoint n8n; Fase 3: Wiki + Multimedia; Fase 4: Encuestas, Torneos, Trivias y Badges).