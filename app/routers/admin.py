from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database import SessionDep
from app.models import Click, Link
from app.schemas import ClickListResponse, LinkListResponse

admin_router = APIRouter(prefix="/api/admin")


@admin_router.get("/links", response_model=LinkListResponse)
async def all_links(db: SessionDep):
    result = await db.execute(select(Link).order_by(Link.id))
    return {"links": result.scalars().all()}


@admin_router.get("/links/{shortcode}/analytics/", response_model=ClickListResponse)
async def get_analytics(shortcode: str, db: SessionDep):
    link = (await db.execute(select(Link).where(Link.short_code == shortcode))).scalars().first()
    if link is None:
        raise HTTPException(status_code=404, detail="Link not found")

    result = await db.execute(
        select(Click).where(Click.link_id == link.id).order_by(Click.created_at)
    )
    return {"analytics": result.scalars().all()}


@admin_router.delete("/links/{id}")
async def delete_link(id: int, db: SessionDep):
    # Clicks are removed through the ORM cascade, which needs the collection
    # loaded up front because lazy loads are not possible on an async session.
    result = await db.execute(
        select(Link).where(Link.id == id).options(selectinload(Link.clicks))
    )
    link = result.scalars().first()
    if link is None:
        raise HTTPException(status_code=404, detail="Link not found")

    await db.delete(link)
    await db.commit()
    return {"message": "Link deleted"}
