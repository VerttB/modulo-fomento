from uuid import UUID

from pydantic import BaseModel, ConfigDict

from src.core.enums import PesquisadorStatus
from src.schemas.territorio import TerritorioIdentidadeRead


class PesquisadorCreate(BaseModel):
    lattes: str | None = None
    nome: str | None = None
    cidade: str | None = None
    territorio_identidade_id: UUID | None = None
    status: PesquisadorStatus = PesquisadorStatus.PENDENTE


class PesquisadorUpdate(BaseModel):
    lattes: str | None = None
    nome: str | None = None
    cidade: str | None = None
    territorio_identidade_id: UUID | None = None
    status: PesquisadorStatus | None = None


class PesquisadorRead(PesquisadorCreate):
    id: UUID
    # imagem field removed from schema
    foto_url: str | None = None
    cep_referencia: str | None = None
    territorio_identidade: TerritorioIdentidadeRead | None = None
    model_config = ConfigDict(from_attributes=True)
