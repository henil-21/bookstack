import enum
import uuid

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class CopyStatus(str, enum.Enum):
    available = "available"
    borrowed = "borrowed"
    maintenance = "maintenance"
    lost = "lost"


class BookCopy(Base):
    __tablename__ = "book_copies"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    book_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True
    )
    barcode: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    shelf_location: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[CopyStatus] = mapped_column(
        Enum(CopyStatus, name="copy_status"), default=CopyStatus.available, nullable=False, index=True
    )

    book: Mapped["Book"] = relationship(back_populates="copies")
    borrowings: Mapped[list["Borrowing"]] = relationship(back_populates="copy")