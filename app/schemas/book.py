import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.copy import CopyStatus


class BookCopyCreate(BaseModel):
    barcode: str = Field(..., min_length=3, max_length=64)
    shelf_location: str = Field(..., min_length=2, max_length=60)
    status: CopyStatus = CopyStatus.available


class BookCopyUpdate(BaseModel):
    shelf_location: str | None = Field(default=None, min_length=2, max_length=60)
    status: CopyStatus | None = None


class BookCopyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    book_id: uuid.UUID
    barcode: str
    shelf_location: str
    status: CopyStatus


class BookCreate(BaseModel):
    isbn: str = Field(..., min_length=10, max_length=20)
    title: str = Field(..., min_length=1, max_length=255)
    author: str = Field(..., min_length=1, max_length=255)
    publisher: str | None = Field(default=None, max_length=150)
    department: str = Field(..., min_length=2, max_length=80)
    course_code: str | None = Field(default=None, max_length=20)
    edition: str | None = Field(default=None, max_length=40)
    published_year: int | None = Field(default=None, ge=1800, le=2100)
    description: str | None = None


class BookUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    author: str | None = Field(default=None, min_length=1, max_length=255)
    publisher: str | None = Field(default=None, max_length=150)
    department: str | None = Field(default=None, min_length=2, max_length=80)
    course_code: str | None = Field(default=None, max_length=20)
    edition: str | None = Field(default=None, max_length=40)
    published_year: int | None = Field(default=None, ge=1800, le=2100)
    description: str | None = None


class BookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    isbn: str
    title: str
    author: str
    publisher: str | None
    department: str
    course_code: str | None
    edition: str | None
    published_year: int | None
    description: str | None
    created_at: datetime
    total_copies: int = 0
    available_copies: int = 0


class BookDetailResponse(BookResponse):
    copies: list[BookCopyResponse] = []