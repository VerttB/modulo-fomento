import argparse
import json
import os
from pathlib import Path
from uuid import UUID

import httpx
from sqlalchemy.exc import SQLAlchemyError

from src.core.config import settings
from src.core.database import SessionLocal
from src.core.exceptions import ExternalLookupError
from src.services.imagens_pesquisadores import candidatos_sem_imagem, preencher_imagem


def ler_checkpoint(path: Path) -> dict:
    if not path.exists():
        return {"ultimo_id": None, "concluido": False}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        UUID(data["ultimo_id"]) if data.get("ultimo_id") else None
        if type(data["concluido"]) is not bool:
            raise ValueError()
        return data
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise ValueError("Checkpoint inválido; confira o arquivo antes de reiniciar.") from error


def salvar_checkpoint(path: Path, cursor: UUID | None, concluido: bool = False):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as file:
        json.dump({"ultimo_id": str(cursor) if cursor else None, "concluido": concluido}, file)
        file.flush()
        os.fsync(file.fileno())
    os.replace(temporary, path)


def executar(checkpoint: Path, tamanho_lote: int = 100, reiniciar: bool = False) -> int:
    if not settings.simcc_researchers_v2_url or not settings.simcc_researchers_v2_url.strip():
        raise ValueError("Configure SIMCC_RESEARCHERS_V2_URL antes de executar o comando.")
    data = {"ultimo_id": None, "concluido": False} if reiniciar else ler_checkpoint(checkpoint)
    cursor = UUID(data["ultimo_id"]) if data["ultimo_id"] else None
    print(json.dumps({"checkpoint": str(checkpoint.resolve()), **data}), flush=True)
    if data["concluido"]:
        print("Varredura já concluída. Use --reiniciar para consultar novamente os que ficaram sem imagem.")
        return 0
    salvar_checkpoint(checkpoint, cursor)
    counts = {"atualizados": 0, "sem_imagem": 0, "ignorados": 0}
    with SessionLocal() as db, httpx.Client(timeout=settings.external_api_timeout_seconds) as client:
        while True:
            candidatos = candidatos_sem_imagem(db, cursor, tamanho_lote)
            if not candidatos:
                salvar_checkpoint(checkpoint, cursor, concluido=True)
                print(json.dumps({"concluido": True, **counts}), flush=True)
                return 0
            for pesquisador_id, lattes in candidatos:
                try:
                    outcome = preencher_imagem(db, client, pesquisador_id, lattes)
                except (ExternalLookupError, SQLAlchemyError):
                    db.rollback()
                    print(json.dumps({"erro": "Falha ao consultar ou gravar. Execute o mesmo comando para retomar.",
                                      "ultimo_id": str(cursor) if cursor else None}), flush=True)
                    return 1
                salvar_checkpoint(checkpoint, pesquisador_id)
                cursor = pesquisador_id
                counts[outcome] += 1
                print(json.dumps({"pesquisador_id": str(cursor), "resultado": outcome, **counts}), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Preenche somente imagens ausentes de pesquisadores com Lattes.")
    parser.add_argument("--tamanho-lote", type=int, default=100, choices=range(1, 501), metavar="1-500")
    parser.add_argument("--checkpoint", type=Path,
                        default=settings.ingestoes_path / "imagens_pesquisadores_lattes.checkpoint.json")
    parser.add_argument("--reiniciar", action="store_true")
    args = parser.parse_args()
    try:
        code = executar(args.checkpoint, args.tamanho_lote, args.reiniciar)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
    raise SystemExit(code)


if __name__ == "__main__":
    main()
