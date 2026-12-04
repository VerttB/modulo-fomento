import uuid

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.enums import PesquisadorStatus
from src.models.base import Base


class Pesquisador(Base):
    __tablename__ = "pesquisadores"

    lattes: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True, index=True)
    nome: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    imagem: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    cidade: Mapped[str | None] = mapped_column(String(255), nullable=True)
    territorio_identidade_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("territorios_identidade.id", ondelete="SET NULL"), nullable=True, index=True
    )
    status: Mapped[PesquisadorStatus] = mapped_column(
        Enum(
            PesquisadorStatus,
            name="pesquisador_status",
            native_enum=True,
            values_callable=lambda enum_type: [member.value for member in enum_type],
        ),
        nullable=False,
        default=PesquisadorStatus.PENDENTE,
        server_default=PesquisadorStatus.PENDENTE.value,
    )

    bolsas: Mapped[list["Bolsa"]] = relationship(back_populates="pesquisador")
    foto: Mapped["FotoPesquisador | None"] = relationship(
        back_populates="pesquisador", cascade="all, delete-orphan", uselist=False
    )
    territorio_identidade: Mapped["TerritorioIdentidade | None"] = relationship(
        back_populates="pesquisadores"
    )

    @property
    def foto_url(self) -> str | None:
        """Retorna a URL da foto do pesquisador, se existir."""
        return self.foto.url if self.foto else None
