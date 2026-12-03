from urllib.parse import quote

import httpx

from src.core.config import settings
from src.core.exceptions import ExternalLookupError


def consultar_imagem_por_lattes(client: httpx.Client, lattes: str) -> tuple[str | None, str]:
    base = settings.simcc_researchers_v2_url
    if not base or not base.strip():
        raise ExternalLookupError("Configure SIMCC_RESEARCHERS_V2_URL.")
    url = f"{base.rstrip('/')}/{quote(lattes.strip(), safe='')}/image"
    try:
        with client.stream("GET", url, follow_redirects=True) as response:
            if response.status_code in (404, 204):
                return None, "sem_imagem"
            response.raise_for_status()
            if not response.headers.get("content-type", "").lower().startswith("image/"):
                raise ExternalLookupError("O SIMCC não retornou conteúdo de imagem.")
    except httpx.HTTPError as error:
        raise ExternalLookupError("Falha ao consultar a imagem no SIMCC.") from error
    return url, "atualizados"
