"""Flow — vizual canvas (React Flow JSON: nodes + edges).

Node types (frontend bilan kelishilgan):
  start, say, ask, llm, branch, http, set_var, webhook, transfer, end
"""
from typing import Any

from sqlalchemy import JSON, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base

from .base import TimestampMixin


class Flow(Base, TimestampMixin):
    __tablename__ = "flows"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    # React Flow holati
    nodes: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    edges: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    # Variables flow ichida ishlatiladigan o'zgaruvchilar (input/output)
    variables: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    agents: Mapped[list["Agent"]] = relationship(back_populates="flow")  # noqa: F821
