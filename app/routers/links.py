from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select, update

from app.database import SessionDep
from app.models import Click, Link
from app.schemas import LinkCreate
from app.templates_config import templates
from app.utils import convert_to_shortcode

router = APIRouter()


@router.get("/{shortcode}")
async def load_link(request: Request, shortcode: str, db: SessionDep):
    result = await db.execute(select(Link).where(Link.short_code == shortcode))
    link = result.scalars().first()

    if link is None:
        return templates.TemplateResponse(
            request=request, name="link_not_found.html", status_code=404
        )

    # The counter is incremented in SQL rather than read-modify-write in
    # Python, so concurrent redirects never lose a count.
    db.add(Click(link_id=link.id))
    await db.execute(
        update(Link).where(Link.id == link.id).values(click_count=Link.click_count + 1)
    )
    await db.commit()

    return RedirectResponse(url=link.original_url, status_code=302)


@router.post("/links/")
async def create_link(request: Request, link: Annotated[LinkCreate, Form()], db: SessionDep):
    original_url = str(link.original_url)

    result = await db.execute(select(Link).where(Link.original_url == original_url))
    existing = result.scalars().first()
    if existing:
        return templates.TemplateResponse(
            request=request,
            name="result.html",
            context={"link": f"{request.base_url}{existing.short_code}"},
        )

    # The short code is the base62 form of the row id, so the row has to be
    # flushed first to get the id, then updated with its code.
    new_link = Link(original_url=original_url)
    db.add(new_link)
    await db.flush()
    new_link.short_code = convert_to_shortcode(new_link.id)
    await db.commit()

    return templates.TemplateResponse(
        request=request,
        name="result.html",
        context={"link": f"{request.base_url}{new_link.short_code}"},
    )
