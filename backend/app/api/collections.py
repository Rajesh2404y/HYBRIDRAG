from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.db.session import get_session
from app.models.entities import Collection, Document, User
from app.schemas.api import CollectionCreate, CollectionOut

router = APIRouter()


@router.get("", response_model=list[CollectionOut])
async def list_collections(user: User = Depends(current_user), session: AsyncSession = Depends(get_session)) -> list[CollectionOut]:
    stmt = (
        select(Collection, func.count(Document.id).label("document_count"))
        .outerjoin(Document, Document.collection_id == Collection.id)
        .where(Collection.owner_id == user.id)
        .group_by(Collection.id)
        .order_by(Collection.updated_at.desc())
    )
    rows = (await session.execute(stmt)).all()
    return [
        CollectionOut(
            id=collection.id,
            name=collection.name,
            description=collection.description,
            color=collection.color,
            created_at=collection.created_at,
            updated_at=collection.updated_at,
            document_count=count,
        )
        for collection, count in rows
    ]


@router.post("", response_model=CollectionOut)
async def create_collection(payload: CollectionCreate, user: User = Depends(current_user), session: AsyncSession = Depends(get_session)) -> CollectionOut:
    collection = Collection(owner_id=user.id, name=payload.name, description=payload.description, color=payload.color)
    session.add(collection)
    await session.commit()
    await session.refresh(collection)
    return CollectionOut(
        id=collection.id,
        name=collection.name,
        description=collection.description,
        color=collection.color,
        created_at=collection.created_at,
        updated_at=collection.updated_at,
        document_count=0,
    )


@router.delete("/{collection_id}")
async def delete_collection(collection_id: str, user: User = Depends(current_user), session: AsyncSession = Depends(get_session)) -> dict:
    collection = await session.scalar(select(Collection).where(Collection.id == collection_id, Collection.owner_id == user.id))
    if not collection:
        raise HTTPException(status_code=404, detail="Collection not found")
    await session.delete(collection)
    await session.commit()
    return {"deleted": True}

