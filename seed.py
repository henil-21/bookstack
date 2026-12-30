from sqlalchemy import select

from app.core.security import hash_password
from app.database import SessionLocal
from app.models.book import Book
from app.models.copy import BookCopy, CopyStatus
from app.models.user import User, UserRole


def seed():
    db = SessionLocal()
    try:
        # 1. Seed users (idempotent)
        users = [
            {
                "name": "Central Librarian",
                "email": "librarian@vit.ac.in",
                "password_hash": hash_password("staff123"),
                "role": UserRole.staff,
                "reg_number": None,
                "department": "Central Library",
            },
            {
                "name": "Henil Patel",
                "email": "henil@vitstudent.ac.in",
                "password_hash": hash_password("student123"),
                "role": UserRole.student,
                "reg_number": "26BCE0001",
                "department": "CSE",
            },
        ]
        for u in users:
            if not db.scalar(select(User).where(User.email == u["email"])):
                db.add(User(**u))
        db.commit()

        # 2. Seed books and physical copies
        catalogue = [
            {
                "isbn": "9780262046305",
                "title": "Introduction to Algorithms",
                "author": "Cormen, Leiserson, Rivest, Stein",
                "publisher": "MIT Press",
                "department": "CSE",
                "course_code": "BCSE202L",
                "edition": "4th",
                "published_year": 2022,
                "copies": [("CLRS-001", "CSE-A1"), ("CLRS-002", "CSE-A1")],
            },
            {
                "isbn": "9780131103627",
                "title": "The C Programming Language",
                "author": "Brian W. Kernighan, Dennis M. Ritchie",
                "publisher": "Prentice Hall",
                "department": "CSE",
                "course_code": "BCSE101N",
                "edition": "2nd",
                "published_year": 1988,
                "copies": [("KR-001", "CSE-B2"), ("KR-002", "CSE-B2")],
            },
            {
                "isbn": "9780073383095",
                "title": "Operating System Concepts",
                "author": "Abraham Silberschatz",
                "publisher": "Wiley",
                "department": "CSE",
                "course_code": "BCSE303L",
                "edition": "10th",
                "published_year": 2018,
                "copies": [("OS-001", "CSE-C1")],
            },
            {
                "isbn": "9788126558148",
                "title": "Higher Engineering Mathematics",
                "author": "B.S. Grewal",
                "publisher": "Khanna Publishers",
                "department": "Mathematics",
                "course_code": "BMAT101L",
                "edition": "44th",
                "published_year": 2017,
                "copies": [("MATH-001", "GEN-D3"), ("MATH-002", "GEN-D3")],
            },
        ]

        for item in catalogue:
            copies = item.pop("copies")
            book = db.scalar(select(Book).where(Book.isbn == item["isbn"]))
            if not book:
                book = Book(**item)
                db.add(book)
                db.flush()

            for barcode, shelf in copies:
                if not db.scalar(select(BookCopy).where(BookCopy.barcode == barcode)):
                    db.add(
                        BookCopy(
                            book_id=book.id,
                            barcode=barcode,
                            shelf_location=shelf,
                            status=CopyStatus.available,
                        )
                    )
        db.commit()
        print("Seed completed successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()