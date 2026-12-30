"""Fault-tolerant, SSRF-safe remote image downloader & WebP converter for n8n news ingest."""

import ipaddress
import logging
import socket
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse

import httpx
from django.core.files.base import ContentFile
from PIL import Image, UnidentifiedImageError

from apps.core.media_utils import convert_to_webp

logger = logging.getLogger(__name__)

ALLOWED_MIME_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
ALLOWED_PIL_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
DOWNLOAD_TIMEOUT = httpx.Timeout(connect=4.0, read=6.0, write=4.0, pool=4.0)


class ImageDownloadError(Exception):
    """Raised internally when a remote image cannot be safely downloaded or validated."""


def _validate_public_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ImageDownloadError("URL de imagen inválida (solo http/https).")

    hostname = parsed.hostname
    try:
        addr_infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise ImageDownloadError(f"No se pudo resolver el host de la imagen: {hostname}") from exc

    for info in addr_infos:
        ip_str = info[4][0]
        ip_obj = ipaddress.ip_address(ip_str)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        ):
            raise ImageDownloadError("Dirección IP de imagen no permitida por seguridad.")

    return parsed.geturl()


def download_and_convert_image(url: str, filename_hint: str = "news-cover") -> tuple[ContentFile | None, str | None]:
    """
    Download a remote image with strict timeout, MIME, SSRF and size checks,
    and convert it to WebP.

    Never raises: returns `(ContentFile, None)` on success, or `(None, warning_reason)` on failure.
    """
    try:
        safe_url = _validate_public_url(url)

        with httpx.Client(
            timeout=DOWNLOAD_TIMEOUT,
            follow_redirects=True,
            max_redirects=3,
            headers={"User-Agent": "BLINKCommunityBot/1.0 (+https://seewa.local)"},
        ) as client:
            with client.stream("GET", safe_url) as response:
                if response.status_code != 200:
                    raise ImageDownloadError(f"HTTP {response.status_code} al descargar imagen.")

                # Validate final URL after redirects too
                final_url = str(response.url)
                if final_url != safe_url:
                    _validate_public_url(final_url)

                content_type = (response.headers.get("content-type") or "").split(";")[0].strip().lower()
                if content_type not in ALLOWED_MIME_TYPES:
                    raise ImageDownloadError(f"Tipo MIME no permitido: {content_type or 'desconocido'}.")

                content_length = response.headers.get("content-length")
                if content_length and content_length.isdigit() and int(content_length) > MAX_IMAGE_BYTES:
                    raise ImageDownloadError("La imagen excede el tamaño máximo permitido (5 MB).")

                chunks = bytearray()
                for chunk in response.iter_bytes(chunk_size=65536):
                    chunks.extend(chunk)
                    if len(chunks) > MAX_IMAGE_BYTES:
                        raise ImageDownloadError("La imagen excede el tamaño máximo permitido (5 MB).")

        raw_bytes = bytes(chunks)
        if not raw_bytes:
            raise ImageDownloadError("La imagen descargada está vacía.")

        # Verify actual image integrity and format via Pillow
        verify_buf = BytesIO(raw_bytes)
        try:
            with Image.open(verify_buf) as img:
                img_format = (img.format or "").upper()
                img.verify()
        except (UnidentifiedImageError, OSError) as exc:
            raise ImageDownloadError("El archivo descargado no es una imagen válida.") from exc

        if img_format not in ALLOWED_PIL_FORMATS:
            raise ImageDownloadError(f"Formato de imagen no soportado: {img_format}.")

        stem = Path(filename_hint).stem or "news-cover"
        source_file = ContentFile(raw_bytes, name=f"{stem}.{img_format.lower()}")
        webp_file = convert_to_webp(source_file, max_width=1600, max_height=900, quality=82)
        return webp_file, None

    except (ImageDownloadError, httpx.HTTPError, OSError) as exc:
        warning = str(exc)
        logger.warning("n8n ingest image download failed for %s: %s", url, warning)
        return None, warning
