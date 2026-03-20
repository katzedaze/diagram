import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin


class Diagram(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "diagrams"
    __table_args__ = (
        Index("ix_diagrams_user_deleted", "user_id", "is_deleted"),
        Index("ix_diagrams_template_deleted", "is_template", "is_deleted"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), default="Untitled")
    description: Mapped[str | None] = mapped_column(Text)
    diagram_type: Mapped[str] = mapped_column(String(50), default="generic")
    thumbnail_url: Mapped[str | None] = mapped_column(String(512))
    is_template: Mapped[bool] = mapped_column(Boolean, default=False)
    template_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("diagrams.id")
    )
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)

    nodes: Mapped[list["DiagramNode"]] = relationship(
        back_populates="diagram", cascade="all, delete-orphan"
    )
    edges: Mapped[list["DiagramEdge"]] = relationship(
        back_populates="diagram", cascade="all, delete-orphan"
    )
    versions: Mapped[list["DiagramVersion"]] = relationship(
        back_populates="diagram", cascade="all, delete-orphan"
    )


class DiagramNode(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "diagram_nodes"

    diagram_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("diagrams.id"), index=True
    )
    type: Mapped[str] = mapped_column(String(50))
    position_x: Mapped[float] = mapped_column(Float, default=0.0)
    position_y: Mapped[float] = mapped_column(Float, default=0.0)
    width: Mapped[float] = mapped_column(Float, default=150.0)
    height: Mapped[float] = mapped_column(Float, default=40.0)
    data: Mapped[dict] = mapped_column(JSONB, default=dict)
    style: Mapped[dict] = mapped_column(JSONB, default=dict)
    z_index: Mapped[int] = mapped_column(Integer, default=0)

    diagram: Mapped["Diagram"] = relationship(back_populates="nodes")


class DiagramEdge(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "diagram_edges"

    diagram_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("diagrams.id"), index=True
    )
    source_node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("diagram_nodes.id"), index=True
    )
    target_node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("diagram_nodes.id"), index=True
    )
    source_handle: Mapped[str | None] = mapped_column(String(50))
    target_handle: Mapped[str | None] = mapped_column(String(50))
    type: Mapped[str] = mapped_column(String(50), default="bezier")
    data: Mapped[dict] = mapped_column(JSONB, default=dict)
    style: Mapped[dict] = mapped_column(JSONB, default=dict)
    animated: Mapped[bool] = mapped_column(Boolean, default=False)

    diagram: Mapped["Diagram"] = relationship(back_populates="edges")


class DiagramVersion(Base):
    __tablename__ = "diagram_versions"
    __table_args__ = (
        UniqueConstraint("diagram_id", "version_number", name="uq_diagram_version"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    diagram_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("diagrams.id"), index=True
    )
    version_number: Mapped[int] = mapped_column(Integer)
    snapshot: Mapped[dict | None] = mapped_column(JSONB)
    diff: Mapped[dict | None] = mapped_column(JSONB)
    label: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    diagram: Mapped["Diagram"] = relationship(back_populates="versions")


class ShapeLibrary(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "shape_libraries"

    diagram_type: Mapped[str] = mapped_column(String(50))
    name: Mapped[str] = mapped_column(String(255))
    icon: Mapped[str] = mapped_column(String(255))
    default_data: Mapped[dict] = mapped_column(JSONB, default=dict)
    default_style: Mapped[dict] = mapped_column(JSONB, default=dict)
    category: Mapped[str] = mapped_column(String(50))
