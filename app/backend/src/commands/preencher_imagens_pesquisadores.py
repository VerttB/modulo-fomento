import argparse
import json

from sqlalchemy.exc import SQLAlchemyError

from src.core.config import settings
from src.core.database import SessionLocal
from src.services.imagens_pesquisadores import preencher_lote_imagens


def executar(tamanho_lote: int = 100) -> int:
    if not settings.simcc_researchers_v2_url or not settings.simcc_researchers_v2_url.strip():
        raise ValueError("Configure SIMCC_RESEARCHERS_V2_URL antes de executar o comando.")
    total = 0
    with SessionLocal() as db:
        while True:
            try:
                atualizados = preencher_lote_imagens(db, tamanho_lote)
            except SQLAlchemyError:
                db.rollback()
                print(json.dumps({"erro": "Falha ao gravar o lote. Repita o comando para retomar.",
                                  "atualizados": total}), flush=True)
                return 1
            if atualizados is None:
                print(json.dumps({"concluido": True, "atualizados": total}), flush=True)
                return 0
            total += atualizados
            print(json.dumps({"atualizados_no_lote": atualizados, "atualizados": total}), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Preenche URLs de imagem pelo Lattes, sem requisições HTTP.")
    parser.add_argument("--tamanho-lote", type=int, default=100, choices=range(1, 501), metavar="1-500")
    args = parser.parse_args()
    try:
        code = executar(args.tamanho_lote)
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    raise SystemExit(code)


if __name__ == "__main__":
    main()
