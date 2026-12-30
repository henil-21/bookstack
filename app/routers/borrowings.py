import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.deps import get_current_user, require_staff
from app.database import get_db
from app.models.book import Book
from app.models.borrowing import Borrowing
from app.models.copy import BookCopy, CopyStatus
from app.models.user import User
from app.schemas.borrowing import BorrowingResponse

router = APIRouter(prefix="/borrowings", tags=["Borrowings"])


def _calculate_fine(due_at: datetime, returned_at: datetime) -> int:
    # Ensure both timestamps are timezone-aware for safe subtraction
    if due_at.tzinfo is None:
        due_at = due_at.replace(tzinfo=timezone.utc)
    if returned_at.tzinfo is None:
        returned_at = returned_at.replace(tzinfo=timezone.utc)

    overdue_seconds = (returned_at - due_at).total_seconds()
    if overdue_seconds <= 0:
        return 0
    overdue_days = int(overdue_seconds // 86400) + (
        1 if overdue_seconds % 86400 > 0 else 0
    )
    return overdue_days * settings.FINE_PER_DAY


@router.post(
    "/books/{book_id}/borrow",
    response_model=BorrowingResponse,
    status_code=status.HTTP_201_CREATED,
)
def borrow_book(
    book_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not db.get(Book, book_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found",
        )

    # Check active borrow limit
    active_count = db.scalar(
        select(func.count(Borrowing.id)).where(
            Borrowing.user_id == current_user.id,
            Borrowing.returned_at.is_(None),
        )
    )
    if active_count and active_count >= settings.MAX_ACTIVE_BORROWS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum active borrow limit ({settings.MAX_ACTIVE_BORROWS}) reached",
        )

    # Prevent borrowing the exact same title twice simultaneously
    already_borrowed = db.scalar(
        select(Borrowing.id)
        .join(BookCopy, Borrowing.copy_id == BookCopy.id)
        .where(
            Borrowing.user_id == current_user.id,
            Borrowing.returned_at.is_(None),
            BookCopy.book_id == book_id,
        )
    )
    if already_borrowed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have an active borrow for this book",
        )

    # Lock an available copy to prevent race conditions during peak hours (PostgreSQL FOR UPDATE)
    copy_stmt = (
        select(BookCopy)
        .where(
            BookCopy.book_id == book_id,
            BookCopy.status == CopyStatus.available,
        )
        .with_for_update()
        .limit(1)
    )
    available_copy = db.scalar(copy_stmt)
    if not available_copy:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No available copies of this book right now",
        )

    now = datetime.now(timezone.utc)
    due_at = now + timedelta(days=settings.LOAN_DURATION_DAYS)

    available_copy.status = CopyStatus.borrowed
    borrowing = Borrowing(
        user_id=current_user.id,
        copy_id=available_copy.id,
        borrowed_at=now,
        due_at=due_at,
        fine_amount=0,
    )
    db.add(borrowing)
    db.commit()
    db.refresh(borrowing)
    return borrowing


@router.post("/{borrowing_id}/return", response_model=BorrowingResponse)
def return_book(
    borrowing_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    borrowing = db.get(Borrowing, borrowing_id)
    if not borrowing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Borrowing record not found",
        )

    # Only the borrower or staff/admin can return a copy
    if borrowing.user_id != current_user.id and current_user.role.value not in (
        "staff",
        "admin",
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to return this borrowing",
        )

    if borrowing.returned_at is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This book has already been returned",
        )

    now = datetime.now(timezone.utc)
    borrowing.returned_at = now
    borrowing.fine_amount = _calculate_fine(borrowing.due_at, now)

    copy = db.get(BookCopy, borrowing.copy_id)
    if copy:
        copy.status = CopyStatus.available

    db.commit()
    db.refresh(borrowing)
    return borrowing


@router.get("/me", response_model=list[BorrowingResponse])
def get_my_borrowings(
    active_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = (
        select(Borrowing)
        .where(Borrowing.user_id == current_user.id)
        .order_by(Borrowing.borrowed_at.desc())
    )
    if active_only:
        stmt = stmt.where(Borrowing.returned_at.is_(None))
    return db.scalars(stmt).all()


@router.get("", response_model=list[BorrowingResponse])
def list_all_borrowings(
    active_only: bool = False,
    db: Session = Depends(get_db),
    _: User = Depends(require_staff),
):
    stmt = select(Borrowing).order_by(Borrowing.borrowed_at.desc())
    if active_only:
        stmt = stmt.where(Borrowing.returned_at.is_(None))
    return db.scalars(stmt).all()