import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.deps import require_staff
from app.database import get_db
from app.models.book import Book
from app.models.copy import BookCopy, CopyStatus
from app.models.user import User
from app.schemas.book import (
    BookCopyCreate,
    BookCopyResponse,
    BookCopyUpdate,
    BookCreate,
    BookDetailResponse,
    BookResponse,
    BookUpdate,
)

router = APIRouter(prefix="/books", tags=["Books & Copies"])


def _serialize_book(book: Book) -> BookResponse:
    total = len(book.copies)
    available = sum(1 for c in book.copies if c.status == CopyStatus.available)
    return BookResponse(
        id=book.id,
        isbn=book.isbn,
        title=book.title,
        author=book.author,
        publisher=book.publisher,
        department=book.department,
        course_code=book.course_code,
        edition=book.edition,
        published_year=book.published_year,
        description=book.description,
        created_at=book.created_at,
        total_copies=total,
        available_copies=available,
    )


def _serialize_book_detail(book: Book) -> BookDetailResponse:
    base = _serialize_book(book)
    return BookDetailResponse(
        **base.model_dump(),
        copies=[BookCopyResponse.model_validate(c) for c in book.copies],
    )


@router.get("", response_model=list[BookResponse])
def list_books(
    q: str | None = Query(default=None, description="Search title, author, or ISBN"),
    department: str | None = None,
    course_code: str | None = None,
    available_only: bool = False,
    db: Session = Depends(get_db),
):
    stmt = select(Book).options(selectinload(Book.copies)).order_by(Book.title.asc())

    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Book.title.ilike(pattern),
                Book.author.ilike(pattern),
                Book.isbn.ilike(pattern),
            )
        )
    if department:
        stmt = stmt.where(Book.department.ilike(department.strip()))
    if course_code:
        stmt = stmt.where(Book.course_code.ilike(course_code.strip()))

    books = db.scalars(stmt).all()
    results = [_serialize_book(b) for b in books]

    if available_only:
        results = [r for r in results if r.available_copies > 0]
    return results


@router.get("/{book_id}", response_model=BookDetailResponse)
def get_book(book_id: uuid.UUID, db: Session = Depends(get_db)):
    book = db.scalar(
        select(Book).options(selectinload(Book.copies)).where(Book.id == book_id)
    )
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Book not found"
        )
    return _serialize_book_detail(book)


@router.post("", response_model=BookDetailResponse, status_code=status.HTTP_201_CREATED)
def create_book(
    payload: BookCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    if db.scalar(select(Book).where(Book.isbn == payload.isbn)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A book with this ISBN already exists",
        )

    book = Book(**payload.model_dump())
    db.add(book)
    db.commit()
    db.refresh(book)
    return _serialize_book_detail(book)


@router.patch("/{book_id}", response_model=BookDetailResponse)
def update_book(
    book_id: uuid.UUID,
    payload: BookUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    book = db.scalar(
        select(Book).options(selectinload(Book.copies)).where(Book.id == book_id)
    )
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Book not found"
        )

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(book, field, value)

    db.commit()
    db.refresh(book)
    return _serialize_book_detail(book)


@router.post(
    "/{book_id}/copies",
    response_model=BookCopyResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_copy(
    book_id: uuid.UUID,
    payload: BookCopyCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    if not db.get(Book, book_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Book not found"
        )
    if db.scalar(select(BookCopy).where(BookCopy.barcode == payload.barcode)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A copy with this barcode already exists",
        )

    copy = BookCopy(book_id=book_id, **payload.model_dump())
    db.add(copy)
    db.commit()
    db.refresh(copy)
    return copy


@router.patch("/copies/{copy_id}", response_model=BookCopyResponse)
def update_copy(
    copy_id: uuid.UUID,
    payload: BookCopyUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    copy = db.get(BookCopy, copy_id)
    if not copy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Copy not found"
        )

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(copy, field, value)

    db.commit()
    db.refresh(copy)
    return copy