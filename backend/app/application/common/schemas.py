from typing import Generic, List, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PageMeta(BaseModel):
    page: int
    page_size: int
    total_count: int
    total_pages: int


class Page(BaseModel, Generic[T]):
    items: List[T]
    page: int
    page_size: int
    total_count: int
    total_pages: int


class MessageResponse(BaseModel):
    message: str = Field(..., examples=["OK"])
