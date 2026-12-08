from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from src.models import FotoPesquisador, Pesquisador
from src.services.simcc_imagem import montar_url_imagem


def preencher_lote_imagens(db: Session, tamanho_lote: int) -> int | None:
    """Grava um lote atomicamente; os já preenchidos ficam fora da próxima seleção."""
    candidatos = db.execute(select(Pesquisador.id, Pesquisador.lattes).outerjoin(
        FotoPesquisador, FotoPesquisador.pesquisador_id == Pesquisador.id
    ).where(
        Pesquisador.lattes.is_not(None),
        func.trim(Pesquisador.lattes) != "",
        FotoPesquisador.id.is_(None),
    ).order_by(Pesquisador.id).limit(tamanho_lote)).all()
    if not candidatos:
        db.rollback()
        return None
    for pesquisador_id, lattes in candidatos:
        db.add(FotoPesquisador(
            pesquisador_id=pesquisador_id,
            url=montar_url_imagem(lattes),
        ))
    db.commit()
    return len(candidatos)
