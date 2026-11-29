from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlmodel import Session, col, func, or_, select

from app.models import Note, NoteCreate, NotePage, NoteRead, NoteTagLink, NoteUpdate, Tag, User, utcnow
from app.security import CurrentUser, SessionDep

router = APIRouter(prefix="/notes", tags=["notes"])


def _get_or_create_tags(session: Session, names: list[str]) -> list[Tag]:
    if not names:
        return []
    existing = {t.name: t for t in session.exec(select(Tag).where(col(Tag.name).in_(names)))}
    tags = []
    for name in names:
        tag = existing.get(name) or Tag(name=name)
        session.add(tag)
        tags.append(tag)
    return tags


def _get_owned_note(session: Session, note_id: int, user: User) -> Note:
    note = session.get(Note, note_id)
    # Return 404 (not 403) for other users' notes so we don't reveal they exist.
    if note is None or note.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Note not found")
    return note


@router.post("", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
def create_note(payload: NoteCreate, session: SessionDep, user: CurrentUser):
    note = Note(title=payload.title, content=payload.content, owner_id=user.id)
    note.tags = _get_or_create_tags(session, payload.tags)
    session.add(note)
    session.commit()
    session.refresh(note)
    return NoteRead.from_note(note)


@router.get("", response_model=NotePage)
def list_notes(
    session: SessionDep,
    user: CurrentUser,
    is_done: bool | None = None,
    q: Annotated[str | None, Query(description="Search in title and content")] = None,
    tag: Annotated[str | None, Query(description="Only notes with this tag")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    stmt = select(Note).where(Note.owner_id == user.id)
    if is_done is not None:
        stmt = stmt.where(Note.is_done == is_done)
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(or_(col(Note.title).ilike(pattern), col(Note.content).ilike(pattern)))
    if tag:
        stmt = stmt.join(NoteTagLink).join(Tag).where(Tag.name == tag.strip().lower())

    total = session.exec(select(func.count()).select_from(stmt.subquery())).one()
    rows = session.exec(stmt.order_by(col(Note.created_at).desc()).offset(offset).limit(limit)).all()
    return NotePage(items=[NoteRead.from_note(n) for n in rows], total=total, limit=limit, offset=offset)


@router.get("/{note_id}", response_model=NoteRead)
def get_note(note_id: int, session: SessionDep, user: CurrentUser):
    return NoteRead.from_note(_get_owned_note(session, note_id, user))


@router.patch("/{note_id}", response_model=NoteRead)
def update_note(note_id: int, payload: NoteUpdate, session: SessionDep, user: CurrentUser):
    note = _get_owned_note(session, note_id, user)
    updates = payload.model_dump(exclude_unset=True)
    tags = updates.pop("tags", None)
    for key, value in updates.items():
        setattr(note, key, value)
    if tags is not None:
        note.tags = _get_or_create_tags(session, tags)
    note.updated_at = utcnow()
    session.add(note)
    session.commit()
    session.refresh(note)
    return NoteRead.from_note(note)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, session: SessionDep, user: CurrentUser):
    session.delete(_get_owned_note(session, note_id, user))
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
