# Design System — BLINK Community (`seewa`)

> **Propósito:** Guía editorial para la carga de contenido y contrato visual obligatorio para todos los templates Django + Tailwind CSS + HTMX + Alpine.js durante las 5 fases de desarrollo.  
> **Estilo:** *Concert Neon / Pop Vibrante (Versión Limpia y Espaciada)*, basado en `PROJECT_SPEC_v2.md` y `website_propuesta.jpeg`.

---

## 1. Tokens de Color y Tipografía

### 1.1. Paleta Base (Tokens Tailwind)
| Uso | Hex | Clase Tailwind / Token sugerido |
| :--- | :--- | :--- |
| Fondo principal (body) | `#050505` | `bg-[#050505]` (`bg-bp-bg`) |
| Fondo secundario / bandas | `#0B0B0F` | `bg-[#0B0B0F]` (`bg-bp-bg-alt`) |
| Superficie / Tarjetas | `#121216` | `bg-[#121216]` (`bg-bp-surface`) |
| Superficie elevada / hover | `#18181F` | `bg-[#18181F]` (`bg-bp-surface-hover`) |
| Bordes sutiles | `#262632` | `border-[#262632]` (`border-bp-border`) |
| Acento principal (CTA / activo) | `#FF007F` | `bg-[#FF007F]` / `text-[#FF007F]` (`bp-neon`) |
| Acento secundario (tags / barras) | `#F4A7BB` | `text-[#F4A7BB]` / `bg-[#F4A7BB]` (`bp-pink`) |
| Acento suave (hover links) | `#F9A8D4` | `text-[#F9A8D4]` (`bp-pink-soft`) |
| Texto principal | `#F8F9FA` | `text-[#F8F9FA]` (`text-bp-text`) |
| Texto secundario / metadatos | `#A1A1AA` | `text-[#A1A1AA]` (`text-bp-muted`) |

### 1.2. Regla del Efecto *Glow* (Anti-Saturación)
El resplandor rosa neón (`shadow-[0_0_20px_rgba(255,0,127,0.25)]`) se reserva **únicamente** para:
1. El contenedor del **Hero** en el Home.
2. El **botón CTA principal** (`btn-primary`).
3. El estado `hover:` de tarjetas clave (integrantes y publicaciones destacadas).

**Prohibido:** Aplicar *glow* permanente a múltiples tarjetas, títulos o bloques secundarios simultáneamente.

### 1.3. Tipografía
* **Títulos (`font-display`):** `Space Grotesk`, `sans-serif` (pesos `600`, `700`).
* **Cuerpo (`font-sans`):** `Plus Jakarta Sans`, `sans-serif` (pesos `400`, `500`, `600`, `700`).

| Nivel | Clases exactas de Tailwind |
| :--- | :--- |
| Hero H1 | `font-display text-3xl sm:text-4xl lg:text-5xl font-bold tracking-tight leading-tight text-[#F8F9FA]` |
| Título de página (H1) | `font-display text-2xl sm:text-3xl lg:text-4xl font-bold tracking-tight text-[#F8F9FA]` |
| Título de sección (H2) | `font-display text-lg sm:text-xl font-bold uppercase tracking-wider text-[#F8F9FA]` |
| Título de tarjeta (H3) | `font-display text-base sm:text-lg font-semibold leading-snug text-[#F8F9FA]` |
| Cuerpo editorial (artículos) | `font-sans text-base leading-relaxed text-[#E4E4E7]` |
| Subtítulos / extractos | `font-sans text-sm leading-relaxed text-[#A1A1AA]` |
| Metadatos / fechas / contadores | `font-sans text-xs font-medium text-[#A1A1AA]` |

---

## 2. Guía Editorial de Imágenes, Proporciones y Fallbacks

Todas las imágenes subidas al sistema (o descargadas desde n8n) se convierten automáticamente a **WebP** con **calidad 82%** (Pillow) y se sirven con `loading="lazy"` (excepto el Hero, que usa `fetchpriority="high"` y `loading="eager"`).

### 2.1. Tabla de Tamaños, Aspect Ratio y Recorte

| Sección / Elemento | Tamaño recomendado (px) | Aspect Ratio (Tailwind) | Recorte CSS | Peso máx. subida / objetivo WebP | Fallback si no hay imagen |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Hero Home (Noticia destacada)** | `1600 × 900` | `aspect-[16/9]` (desktop: panel derecho con *fade* lateral) | `object-cover object-center` | Máx. 5 MB / ≤ 220 KB | Gradiente `#121216 → #2A081A` con patrón sutil + logo `BLINK Community` |
| **Portada Noticia / Blog (detalle)** | `1280 × 720` | `aspect-video` (`16:9`) | `object-cover object-center` | Máx. 5 MB / ≤ 180 KB | Tarjeta oscura con gradiente neón sutil e ícono `newspaper` / `book-open` |
| **Miniatura Noticia / Blog (cards)** | `640 × 360` | `aspect-video` (`16:9`) | `object-cover object-center` | Generado auto / ≤ 60 KB | Mismo fallback de detalle escalado |
| **Avatar Integrante (Home / Wiki)** | `600 × 600` | `aspect-square` (`1:1`, circular `rounded-full`) | **`object-cover object-top`** | Máx. 3 MB / ≤ 80 KB | Círculo oscuro con borde del color de la integrante e inicial centrada |
| **Portada Ficha Integrante (Wiki)** | `1600 × 600` | `aspect-[16/6]` | **`object-cover object-top`** | Máx. 5 MB / ≤ 200 KB | Gradiente con el color de acento de la integrante |
| **Portada de Álbum (Discografía)** | `800 × 800` | `aspect-square` (`1:1`) | `object-cover object-center` | Máx. 3 MB / ≤ 120 KB | Cuadrado `#18181F` con ícono `disc-3` |
| **Banner de Era (Línea de tiempo)** | `1200 × 500` | `aspect-[12/5]` | `object-cover object-center` | Máx. 4 MB / ≤ 160 KB | Gradiente con `era.accent_color` |
| **Galería — Fotos** | Mín. `1200` lado largo | `aspect-[4/3]` en grid (proporción original en modal) | `object-cover object-top` (si hay personas) o `object-center` | Máx. 6 MB / ≤ 250 KB | Contenedor `#18181F` con ícono `image-off` |
| **Galería — Videos (Facade)** | `1280 × 720` | `aspect-video` (`16:9`) | `object-cover object-center` | Miniatura remota o WebP ≤ 90 KB | Fondo `#18181F` + botón `play` rosa neón |
| **Avatar de Usuario** | `400 × 400` | `aspect-square` (`1:1`, `rounded-full`) | **`object-cover object-top`** | Máx. 2 MB / ≤ 40 KB | Círculo con iniciales del usuario + anillo del color de su Bias |
| **Open Graph / Social Share** | `1200 × 630` | `1.91:1` | `object-cover object-center` | ≤ 180 KB | Imagen estática `static/img/og-default.webp` |

> **Regla obligatoria para retratos:** Cualquier foto donde aparezcan Jisoo, Jennie, Rosé, Lisa o avatares de usuarios debe usar siempre **`object-top`** para evitar cortar rostros o cabezas en pantallas móviles o tarjetas compactas.

---

## 3. Espaciado, Contenedores, Cuadrícula y `line-clamp`

Para evitar que el Home o los listados se sientan pegados o saturados, estas reglas son fijas:

### 3.1. Contenedores y Ritmo Vertical
* **Contenedor principal:** `max-w-7xl mx-auto px-4 sm:px-6 lg:px-8`
* **Contenedor de lectura (Blog / Noticias / Wiki texto):** `max-w-3xl mx-auto`
* **Separación entre secciones del Home:** `py-12 md:py-16` o contenedor padre con `space-y-14 md:space-y-16`
* **Separación entre encabezado de sección y su grid:** `mb-6 md:mb-8`
* **Padding interno de tarjetas:** `p-5 sm:p-6` (Hero: `p-6 sm:p-10 lg:p-12`)
* **Gap estándar entre tarjetas:** `gap-6 lg:gap-8`

### 3.2. Cuadrículas Responsive Estándar
* **Bloque Integrantes ("Elige tu Bias"):** `grid grid-cols-2 lg:grid-cols-4 gap-5 lg:gap-6`
* **Home — Destacados + Encuesta:** `grid grid-cols-1 lg:grid-cols-12 gap-8 items-start` (Izquierda `lg:col-span-8`, Derecha `lg:col-span-4`)
* **Home — Preview Galería:** `grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6`
* **Listados (Noticias / Blog / Discografía):** `grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 lg:gap-8`

### 3.3. Reglas de Truncado (`line-clamp`)
Ninguna tarjeta debe crecer desproporcionadamente por títulos o resúmenes largos:
* **Título en tarjeta de Noticia/Blog:** `line-clamp-2`
* **Extracto/resumen en tarjeta:** `line-clamp-2` (máx. `line-clamp-3` en cards horizontales del Home)
* **Título en tarjeta de Galería:** `line-clamp-1`
* **Nombre de canción en Torneos / Encuestas:** `line-clamp-1`

---

## 4. Componentes Exactos en Tailwind CSS

### 4.1. Botones
* **Primario (CTA principal):**
  ```html
  class="inline-flex items-center justify-center gap-2 rounded-full bg-[#FF007F] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-[#E60073] shadow-[0_0_20px_rgba(255,0,127,0.25)] focus:outline-none focus:ring-2 focus:ring-[#FF007F] focus:ring-offset-2 focus:ring-offset-[#050505] disabled:opacity-50 disabled:cursor-not-allowed"
  ```
* **Secundario (Outline oscuro, ej. "Elegir como Bias" / "Ver todas"):**
  ```html
  class="inline-flex items-center justify-center gap-2 rounded-full border border-[#262632] bg-[#121216] px-4 py-2 text-xs sm:text-sm font-medium text-[#F8F9FA] transition hover:border-[#FF007F]/60 hover:bg-[#18181F] hover:text-[#F9A8D4]"
  ```
* **Ghost / Enlace de acción ("Ver Galería Completa →"):**
  ```html
  class="inline-flex items-center gap-1.5 text-sm font-medium text-[#F4A7BB] transition hover:text-[#FF007F]"
  ```
* **Peligro / Reportar:**
  ```html
  class="inline-flex items-center gap-1.5 rounded-full border border-red-500/30 bg-red-500/10 px-3 py-1.5 text-xs font-medium text-red-300 transition hover:bg-red-500/20"
  ```

### 4.2. Tarjetas
* **Tarjeta base:**
  ```html
  class="rounded-2xl border border-[#262632] bg-[#121216] p-5 sm:p-6 transition hover:border-[#FF007F]/40"
  ```
* **Tarjeta interactiva destacada (con glow en hover):**
  ```html
  class="group rounded-2xl border border-[#262632] bg-[#121216] p-5 sm:p-6 transition duration-200 hover:-translate-y-0.5 hover:border-[#FF007F]/60 hover:shadow-[0_0_20px_rgba(255,0,127,0.18)]"
  ```
* **Contenedor Hero (Home):**
  ```html
  class="relative overflow-hidden rounded-3xl border border-[#FF007F]/40 bg-[#121216] shadow-[0_0_25px_rgba(255,0,127,0.20)]"
  ```

### 4.3. Inputs y Formularios
* **Input / Select / Textarea:**
  ```html
  class="w-full rounded-xl border border-[#262632] bg-[#0B0B0F] px-4 py-2.5 text-sm text-[#F8F9FA] placeholder-[#71717A] transition focus:border-[#FF007F] focus:outline-none focus:ring-2 focus:ring-[#FF007F]/25"
  ```
* **Buscador del Header:**
  ```html
  class="w-44 lg:w-56 rounded-full border border-[#262632] bg-[#121216] py-2 pl-9 pr-4 text-sm text-[#F8F9FA] placeholder-[#71717A] transition focus:w-64 focus:border-[#FF007F] focus:outline-none"
  ```
* **Label:** `block text-xs font-semibold uppercase tracking-wider text-[#A1A1AA] mb-1.5`
* **Error de validación:** `mt-1.5 text-xs text-red-400`

### 4.4. Badges de Categoría y Estado
* **Tag de sección / categoría (Noticias, Blog, Tour, Teorías):**
  ```html
  class="inline-flex items-center gap-1 rounded-full border border-[#FF007F]/30 bg-[#FF007F]/10 px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-[#F4A7BB]"
  ```
* **Tag neutro (año, era, metadato):**
  ```html
  class="inline-flex items-center rounded-full border border-[#262632] bg-[#18181F] px-2.5 py-0.5 text-[11px] font-medium text-[#A1A1AA]"
  ```

### 4.5. Badges de Bias (Perfiles y Comentarios)
Formato base: `inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide`

| Bias | Clases exactas de color | Anillo de Avatar |
| :--- | :--- | :--- |
| **Jisoo** | `border-[#9B5DE5]/40 bg-[#9B5DE5]/15 text-[#D8B4FE]` | `ring-2 ring-[#9B5DE5] shadow-[0_0_14px_rgba(155,93,229,0.45)]` |
| **Jennie** | `border-[#F4A7BB]/40 bg-[#F4A7BB]/15 text-[#F9A8D4]` | `ring-2 ring-[#F4A7BB] shadow-[0_0_14px_rgba(244,167,187,0.45)]` |
| **Rosé** | `border-[#E2A0A0]/40 bg-[#E2A0A0]/15 text-[#F3C6C6]` | `ring-2 ring-[#E2A0A0] shadow-[0_0_14px_rgba(226,160,160,0.45)]` |
| **Lisa** | `border-[#FACC15]/40 bg-[#FACC15]/15 text-[#FDE047]` | `ring-2 ring-[#FACC15] shadow-[0_0_14px_rgba(250,204,21,0.45)]` |
| **OT4** | `border-[#FF007F]/50 bg-gradient-to-r from-[#FF007F]/20 to-[#9B5DE5]/20 text-[#F9A8D4]` | `ring-2 ring-[#FF007F] shadow-[0_0_14px_rgba(255,0,127,0.45)]` |

---

## 5. Iconografía, Estados Vacíos, Toasts y Carga HTMX

### 5.1. Librería Única de Iconografía: **Lucide Icons**
* Usar exclusivamente **Lucide** en SVG inline (vía *template tag* o parciales `templates/icons/`), sin mezclar FontAwesome ni Heroicons.
* **Tamaños estándar:** `w-4 h-4` (botones, metadatos, badges), `w-5 h-5` (navbar, inputs), `w-8 h-8` (estados vacíos).
* **Trazo estándar:** `stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"`.

### 5.2. Estados Vacíos (*Empty States*)
Usar cuando no haya resultados de búsqueda, comentarios, encuestas activas o elementos en galería:
```html
<div class="flex flex-col items-center justify-center rounded-2xl border border-dashed border-[#262632] bg-[#121216]/60 px-6 py-12 text-center">
  <div class="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-[#18181F] text-[#F4A7BB]">
    <!-- Ícono Lucide w-6 h-6 -->
  </div>
  <h3 class="font-display text-base font-semibold text-[#F8F9FA]">Aún no hay contenido aquí</h3>
  <p class="mt-1 max-w-sm text-sm text-[#A1A1AA]">Descripción breve y útil para el usuario.</p>
</div>
```

### 5.3. Notificaciones *Toast* (Django Messages + HTMX `HX-Trigger`)
Posición fija `fixed bottom-5 right-5 z-50 flex flex-col gap-3 max-w-sm w-full` con auto-cierre en Alpine.js (4–5 s):
* **Éxito:** `rounded-xl border border-emerald-500/30 bg-[#121216]/95 px-4 py-3 text-sm text-emerald-200 shadow-lg backdrop-blur`
* **Info / Bias actualizado:** `rounded-xl border border-[#FF007F]/40 bg-[#121216]/95 px-4 py-3 text-sm text-[#F8F9FA] shadow-lg backdrop-blur`
* **Advertencia:** `rounded-xl border border-amber-500/30 bg-[#121216]/95 px-4 py-3 text-sm text-amber-200 shadow-lg backdrop-blur`
* **Error:** `rounded-xl border border-red-500/40 bg-[#121216]/95 px-4 py-3 text-sm text-red-200 shadow-lg backdrop-blur`

### 5.4. Estados de Carga de HTMX
Configurar los estilos estándar para transiciones limpias sin saltos visuales:
* **Indicador inline (en botones de voto, Bias o comentarios):**
  ```html
  <span class="htmx-indicator inline-flex items-center gap-1.5 text-xs text-[#F4A7BB]">
    <svg class="h-4 w-4 animate-spin" ...></svg>
    Cargando...
  </span>
  ```
* **Atenuado del bloque en recarga (filtros de galería, paginación, torneos):**
  Usar la clase de transición en el contenedor destino (`[.htmx-request_&]:opacity-50 transition-opacity duration-150`) o un *skeleton* `#18181F animate-pulse rounded-2xl` cuando el reemplazo tarde más de 150 ms.
* **Deshabilitar botón durante petición:** Añadir `hx-disabled-elt="this"` en botones de envío (votar, comentar, reportar) para evitar envíos duplicados.
