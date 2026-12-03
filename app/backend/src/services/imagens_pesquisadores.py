from uuid import UUID

import httpx
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from src.models import FotoPesquisador, Pesquisador
from src.services.simcc_imagem import consultar_imagem_por_lattes


def candidatos_sem_imagem(db: Session, apos_id: UUID | None, tamanho_lote: int):
    query = select(Pesquisador.id, Pesquisador.lattes).where(
        Pesquisador.lattes.is_not(None), func.trim(Pesquisador.lattes) != "",
        or_(Pesquisador.imagem.is_(None), func.trim(Pesquisador.imagem) == ""),
    ).order_by(Pesquisador.id).limit(tamanho_lote)
    if apos_id is not None:
        query = query.where(Pesquisador.id > apos_id)
    rows = db.execute(query).all()
    db.rollback()
    return rows


def preencher_imagem(db: Session, client: httpx.Client, pesquisador_id: UUID, lattes: str) -> str:
    """Confirma a gravação antes de permitir que o comando avance o checkpoint."""
    existente = db.scalar(select(FotoPesquisador.url).where(
        FotoPesquisador.pesquisador_id == pesquisador_id
    ))
    db.rollback()
    if existente:
        url = existente
    else:
        url, resultado = consultar_imagem_por_lattes(client, lattes)
        if not url:
            return resultado
    if not url:
        return "sem_imagem"
    changed = db.execute(update(Pesquisador).where(
        Pesquisador.id == pesquisador_id,
        Pesquisador.lattes == lattes,
        or_(Pesquisador.imagem.is_(None), func.trim(Pesquisador.imagem) == ""),
    ).values(imagem=url)).rowcount
    db.commit()
    return "atualizados" if changed else "ignorados"
