from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TerritorioIdentidadeRead(BaseModel):
    id: UUID
    nome: str
    nome_normalizado: str
    model_config = ConfigDict(from_attributes=True)
