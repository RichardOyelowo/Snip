import os
from typing import Annotated
from fastapi import Depends
from dotenv import load_dotenv
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker


load_dotenv()

class Base(DeclarativeBase):
    pass

engine = create_async_engine(os.getenv("DATABASE_URL"))


def session_factory(bind):
    # Attributes stay loaded after commit. With the default, reading
    # new_link.short_code after the commit triggers a lazy refresh, which
    # an async session cannot do outside of await and raises MissingGreenlet.
    # The tests build their session the same way so they share this setting.
    return async_sessionmaker(bind, expire_on_commit=False)


async_session = session_factory(engine)

async def get_session():
    async with async_session() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
