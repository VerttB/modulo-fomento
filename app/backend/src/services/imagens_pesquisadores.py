from sqlalchemy import and_, case, func, or_, select, update
from sqlalchemy.orm import Session

from src.models import Pesquisador
from src.services.simcc_imagem import montar_url_imagem


def preencher_lote_imagens(db: Session, tamanho_lote: int) -> int | None:
    """Grava um lote atomicamente; os já preenchidos ficam fora da próxima seleção."""
    imagem_ausente = or_(Pesquisador.imagem.is_(None), func.trim(Pesquisador.imagem) == "")
    candidatos = db.execute(select(Pesquisador.id, Pesquisador.lattes).where(
        Pesquisador.lattes.is_not(None), func.trim(Pesquisador.lattes) != "", imagem_ausente,
    ).order_by(Pesquisador.id).limit(tamanho_lote)).all()
    if not candidatos:
        db.rollback()
        return None
    urls = {pesquisador_id: montar_url_imagem(lattes) for pesquisador_id, lattes in candidatos}
    unchanged = or_(*[
        and_(Pesquisador.id == pesquisador_id, Pesquisador.lattes == lattes)
        for pesquisador_id, lattes in candidatos
    ])
    result = db.execute(update(Pesquisador).where(unchanged, imagem_ausente).values(
        imagem=case(urls, value=Pesquisador.id),
    ), execution_options={"synchronize_session": False})
    db.commit()
    return result.rowcount
