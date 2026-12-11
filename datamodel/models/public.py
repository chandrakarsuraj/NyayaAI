import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    false,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from datamodel.models import Base
from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    Date,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Index,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import relationship

class User(Base):
    __tablename__ = "users"
    __table_args__ = {"schema": "public"}

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    firebase_uid = Column(
        String(255),
        unique=True,
        nullable=False,
    )

    email = Column(
        String(255),
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    conversations = relationship(
        "Conversation",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class Conversation(Base):
    __tablename__ = "conversations"

    __table_args__ = (
        Index(
            "idx_conversations_user_updated",
            "user_id",
            "updated_at",
        ),
        {"schema": "public"},
    )

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("public.users.id", ondelete="CASCADE"),
        nullable=False,
    )

    title = Column(
        String(255),
        nullable=False,
        default="New Chat",
    )

    is_archived = Column(
        Boolean,
        nullable=False,
        default=False,
    )

    is_deleted = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user = relationship(
        "User",
        back_populates="conversations",
    )




class Cases(Base):
    __tablename__ = "cases"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    neutral_citation = Column(String(100), unique=True, index=True)
    case_title = Column(Text, nullable=False)
    citation_year = Column(Integer)
    scr_citation = Column(String(150))
    case_number = Column(String(255))

    court = Column(String(255), default="Supreme Court of India")
    decision_date = Column(Date)
    judges = Column(JSONB)
    bench_strength = Column(Integer)

    subject = Column(Text)
    legal_issue = Column(Text)
    disposal_nature = Column(String(100))

    source_path = Column(String(500))
    metadata_json = Column(JSONB)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at =  Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    documents = relationship(
        "Document",
        back_populates="case",
        cascade="all, delete-orphan",
    )


class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    case_id = Column(
        UUID(as_uuid=True),
        ForeignKey("cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    source_filename = Column(String(500), nullable=False)
    document_hash = Column(String(64), nullable=False, unique=True)

    language = Column(String(20), default="en")
    page_count = Column(Integer)
    extraction_status = Column(String(50), default="pending")

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    case = relationship("Cases", back_populates="documents")