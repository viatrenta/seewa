# API de Ingesta de Noticias para n8n (`POST /api/v1/news/ingest/`)

Este endpoint permite enviar noticias automatizadas desde **n8n** hacia **BLINK Community (`seewa`)** con:

- Autenticación mediante `X-API-Key` o `Authorization: Bearer <token>` (configurado en `.env` con `N8N_API_KEY`).
- **Idempotencia por `source_url`**: si la URL ya existe en la base de datos, responde `200 OK` sin duplicar registros.
- **Descarga segura y tolerante a fallos** de `featured_image_url`:
  - Timeout corto (conexión 4 s, lectura 6 s).
  - Validación de IP pública (protección SSRF), MIME (`image/jpeg`, `image/png`, `image/webp`) y tamaño máximo (5 MB).
  - Conversión automática a `WebP` (máx. 1600×900, calidad 82%) guardada en `STORAGES` (volumen local Docker o Cloudflare R2).
  - Si la descarga o validación falla, la noticia **se guarda igualmente** sin imagen y el detalle queda en logs y en `image_warning`.

---

## Ejemplo de Payload JSON

```json
{
  "title": "BLACKPINK anuncia nuevas fechas del World Tour en Latinoamérica",
  "summary": "La gira mundial suma presentaciones adicionales con preventa exclusiva para fans.",
  "body": "## Nuevas fechas confirmadas\n\nBLACKPINK confirmó nuevas presentaciones...\n\n- **Preventa:** Próximo viernes\n- **Venta general:** Lunes siguiente",
  "source_name": "Soompi",
  "source_url": "https://www.soompi.com/article/ejemplo-blackpink-tour-2026",
  "featured_image_url": "https://images.ejemplo.com/blackpink-tour.jpg",
  "original_published_at": "2026-12-30T10:00:00Z",
  "status": "draft",
  "is_featured": false,
  "tags": ["World Tour", "Conciertos"],
  "related_members": ["jisoo", "jennie", "rose", "lisa"]
}
```

---

## Ejemplos con `curl`

### Opción A: Header `X-API-Key`

```bash
curl -X POST "https://tu-dominio.com/api/v1/news/ingest/" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: TU_N8N_API_KEY" \
  -d '{
    "title": "Lisa estrena nuevo videoclip oficial",
    "summary": "El sencillo ya se encuentra disponible en todas las plataformas.",
    "body": "Detalles completos del estreno y créditos de producción.",
    "source_name": "Billboard",
    "source_url": "https://www.billboard.com/ejemplo-lisa-mv",
    "featured_image_url": "https://ejemplo.com/portada.jpg",
    "status": "draft",
    "tags": ["Lisa", "Estreno"],
    "related_members": ["lisa"]
  }'
```

### Opción B: Header `Authorization: Bearer`

```bash
curl -X POST "https://tu-dominio.com/api/v1/news/ingest/" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer TU_N8N_API_KEY" \
  -d '{
    "title": "Jisoo confirma participación en festival internacional",
    "body": "La artista formará parte del cartel principal.",
    "source_url": "https://ejemplo.com/jisoo-festival",
    "status": "draft",
    "related_members": ["jisoo"]
  }'
```

---

## Respuestas esperadas

- **`201 Created`** — Noticia creada correctamente (con o sin imagen; revisa `image_downloaded` e `image_warning`).
- **`200 OK`** — Duplicado detectado por `source_url` (`"created": false, "duplicate": true`).
- **`401 Unauthorized`** — Falta `X-API-Key` / `Bearer` o no coincide con `N8N_API_KEY`.
- **`422 Unprocessable Entity`** — Payload JSON inválido (falta `title` o `body`, o `status` distinto de `draft`/`published`).
