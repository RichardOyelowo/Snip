from datetime import datetime

from pydantic import BaseModel, ConfigDict, HttpUrl


class LinkCreate(BaseModel):
    original_url: HttpUrl


class LinkResponse(BaseModel):
    id: int
    original_url: str
    short_code: str
    click_count: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ClickResponse(BaseModel):
    id: int
    link_id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class LinkListResponse(BaseModel):
    links: list[LinkResponse]


class ClickListResponse(BaseModel):
    analytics: list[ClickResponse]
