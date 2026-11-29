"""Database tables and the request/response schemas built on them.

Tables:  User 1───* Note *───* Tag   (NoteTagLink is the many-to-many join table)
"""

from datetime import UTC, datetime

from pydantic import EmailStr, field_validator
from sqlmodel import Field, Relationship, SQLModel


def utcnow() -> datetime:
    return datetime.now(UTC)


# ---------- Tables ----------


class NoteTagLink(SQLModel, table=True):
    note_id: int | None = Field(default=None, foreign_key="note.id", primary_key=True, ondelete="CASCADE")
    tag_id: int | None = Field(default=None, foreign_key="tag.id", primary_key=True, ondelete="CASCADE")


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    hashed_password: str
    created_at: datetime = Field(default_factory=utcnow)

    notes: list["Note"] = Relationship(back_populates="owner", cascade_delete=True)


class Tag(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)

    notes: list["Note"] = Relationship(back_populates="tags", link_model=NoteTagLink)


class Note(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(index=True, max_length=200)
    content: str
    is_done: bool = Field(default=False, index=True)
    created_at: datetime = Field(default_factory=utcnow, index=True)
    updated_at: datetime = Field(default_factory=utcnow)
    owner_id: int = Field(foreign_key="user.id", index=True, ondelete="CASCADE")

    owner: User | None = Relationship(back_populates="notes")
    tags: list[Tag] = Relationship(back_populates="notes", link_model=NoteTagLink)


# ---------- Schemas (what the API accepts / returns) ----------


class UserCreate(SQLModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserRead(SQLModel):
    id: int
    email: str
    created_at: datetime


class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"


def _clean_tags(tags: list[str] | None) -> list[str] | None:
    if tags is None:
        return None
    # lowercase, trim, drop blanks and duplicates (keeping order)
    return list(dict.fromkeys(t.strip().lower() for t in tags if t.strip()))


class NoteCreate(SQLModel):
    title: str = Field(min_length=1, max_length=200)
    content: str
    tags: list[str] = []

    @field_validator("tags")
    @classmethod
    def normalize_tags(cls, v: list[str]) -> list[str]:
        return _clean_tags(v)


class NoteUpdate(SQLModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = None
    is_done: bool | None = None
    tags: list[str] | None = None

    @field_validator("tags")
    @classmethod
    def normalize_tags(cls, v: list[str] | None) -> list[str] | None:
        return _clean_tags(v)


class NoteRead(SQLModel):
    id: int
    title: str
    content: str
    is_done: bool
    created_at: datetime
    updated_at: datetime
    tags: list[str]

    @classmethod
    def from_note(cls, note: Note) -> "NoteRead":
        return cls(
            id=note.id,
            title=note.title,
            content=note.content,
            is_done=note.is_done,
            created_at=note.created_at,
            updated_at=note.updated_at,
            tags=sorted(t.name for t in note.tags),
        )


class NotePage(SQLModel):
    items: list[NoteRead]
    total: int
    limit: int
    offset: int
