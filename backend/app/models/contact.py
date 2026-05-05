"""Contact + ContactList — bot kim bilan suhbatlashishini bilish uchun."""
from typing import Any

from sqlalchemy import JSON, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base

from .base import TimestampMixin


class Contact(Base, TimestampMixin):
    __tablename__ = "contacts"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    full_name: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255))
    notes: Mapped[str | None] = mapped_column(Text)

    # Custom fields (CSV import yoki API'dan kelgan har xil ma'lumot)
    custom_data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    list_items: Mapped[list["ContactListItem"]] = relationship(
        back_populates="contact", cascade="all, delete-orphan",
    )


class ContactList(Base, TimestampMixin):
    __tablename__ = "contact_lists"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    items: Mapped[list["ContactListItem"]] = relationship(
        back_populates="contact_list", cascade="all, delete-orphan",
    )


class ContactListItem(Base):
    __tablename__ = "contact_list_items"

    contact_list_id: Mapped[int] = mapped_column(
        ForeignKey("contact_lists.id", ondelete="CASCADE"), primary_key=True,
    )
    contact_id: Mapped[int] = mapped_column(
        ForeignKey("contacts.id", ondelete="CASCADE"), primary_key=True,
    )

    contact_list: Mapped["ContactList"] = relationship(back_populates="items")
    contact: Mapped["Contact"] = relationship(back_populates="list_items")
