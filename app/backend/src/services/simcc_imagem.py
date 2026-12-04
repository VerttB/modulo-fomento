from urllib.parse import quote, urlsplit

from src.core.config import settings


def montar_url_imagem(lattes: str) -> str:
    base = (settings.simcc_researchers_v2_url or "").strip().rstrip("/")
    parts = urlsplit(base)
    if parts.scheme not in {"http", "https"} or not parts.hostname or parts.query or parts.fragment:
        raise ValueError("Configure SIMCC_RESEARCHERS_V2_URL com a URL base da API v2 de pesquisadores.")
    return f"{base}/{quote(lattes.strip(), safe='')}/image"
