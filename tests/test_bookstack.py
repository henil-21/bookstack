from datetime import datetime, timedelta, timezone

from app.config import settings
from app.models.borrowing import Borrowing
from tests.conftest import register_and_login


def _create_book_with_copies(client, staff_headers, isbn: str, title: str, num_copies: int = 1):
    resp = client.post(
        "/books",
        headers=staff_headers,
        json={
            "isbn": isbn,
            "title": title,
            "author": "Test Author",
            "department": "CSE",
            "course_code": "BCSE202L",
        },
    )
    assert resp.status_code == 201, resp.text
    book = resp.json()

    for i in range(num_copies):
        copy_resp = client.post(
            f"/books/{book['id']}/copies",
            headers=staff_headers,
            json={
                "barcode": f"{isbn}-C{i + 1}",
                "shelf_location": f"A-{i + 1}",
            },
        )
        assert copy_resp.status_code == 201, copy_resp.text
    return book


def test_health_check(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_auth_register_duplicate_and_me(client):
    headers, _ = register_and_login(
        client,
        name="Aarav",
        email="aarav@vitstudent.ac.in",
        reg_number="26BCE0001",
    )
    # Duplicate email returns 409
    dup = client.post(
        "/auth/register",
        json={
            "name": "Aarav 2",
            "email": "aarav@vitstudent.ac.in",
            "password": "secret123",
            "role": "student",
        },
    )
    assert dup.status_code == 409

    me = client.get("/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "aarav@vitstudent.ac.in"


def test_student_cannot_create_book(client):
    student_headers, _ = register_and_login(
        client, name="Student", email="s1@vitstudent.ac.in"
    )
    resp = client.post(
        "/books",
        headers=student_headers,
        json={
            "isbn": "9780131103627",
            "title": "The C Programming Language",
            "author": "Kernighan & Ritchie",
            "department": "CSE",
        },
    )
    assert resp.status_code == 403


def test_borrow_return_and_availability_counts(client):
    staff_headers, _ = register_and_login(
        client, name="Librarian", email="lib@vit.ac.in", role="staff"
    )
    student_headers, _ = register_and_login(
        client, name="Student", email="s2@vitstudent.ac.in"
    )

    book = _create_book_with_copies(
        client, staff_headers, "9780262046305", "Introduction to Algorithms", num_copies=1
    )

    # Borrow the only copy
    b_resp = client.post(f"/borrowings/books/{book['id']}/borrow", headers=student_headers)
    assert b_resp.status_code == 201
    borrowing = b_resp.json()
    assert borrowing["fine_amount"] == 0

    # Available copies drops to 0
    detail = client.get(f"/books/{book['id']}").json()
    assert detail["total_copies"] == 1
    assert detail["available_copies"] == 0

    # Borrowing same book again returns 409
    dup = client.post(f"/borrowings/books/{book['id']}/borrow", headers=student_headers)
    assert dup.status_code == 409

    # Return book on time -> fine is 0, copy becomes available again
    r_resp = client.post(f"/borrowings/{borrowing['id']}/return", headers=student_headers)
    assert r_resp.status_code == 200
    assert r_resp.json()["fine_amount"] == 0
    assert r_resp.json()["returned_at"] is not None

    # Returning a second time returns 409
    r_dup = client.post(f"/borrowings/{borrowing['id']}/return", headers=student_headers)
    assert r_dup.status_code == 409

    detail_after = client.get(f"/books/{book['id']}").json()
    assert detail_after["available_copies"] == 1


def test_out_of_stock_returns_409_for_second_student(client):
    staff_headers, _ = register_and_login(
        client, name="Librarian", email="lib2@vit.ac.in", role="staff"
    )
    s1_headers, _ = register_and_login(client, name="S1", email="s1a@vitstudent.ac.in")
    s2_headers, _ = register_and_login(client, name="S2", email="s2a@vitstudent.ac.in")

    book = _create_book_with_copies(
        client, staff_headers, "9780132350884", "Clean Code", num_copies=1
    )
    assert client.post(f"/borrowings/books/{book['id']}/borrow", headers=s1_headers).status_code == 201
    # Last copy already taken -> 409
    assert client.post(f"/borrowings/books/{book['id']}/borrow", headers=s2_headers).status_code == 409


def test_max_active_borrows_limit(client):
    staff_headers, _ = register_and_login(
        client, name="Librarian", email="lib3@vit.ac.in", role="staff"
    )
    student_headers, _ = register_and_login(
        client, name="Student", email="limit@vitstudent.ac.in"
    )

    for i in range(settings.MAX_ACTIVE_BORROWS + 1):
        book = _create_book_with_copies(
            client, staff_headers, f"978000000000{i}", f"Book {i}", num_copies=1
        )
        resp = client.post(f"/borrowings/books/{book['id']}/borrow", headers=student_headers)
        if i < settings.MAX_ACTIVE_BORROWS:
            assert resp.status_code == 201
        else:
            assert resp.status_code == 400


def test_overdue_fine_calculation(client, db_session):
    staff_headers, _ = register_and_login(
        client, name="Librarian", email="lib4@vit.ac.in", role="staff"
    )
    student_headers, _ = register_and_login(
        client, name="Student", email="overdue@vitstudent.ac.in"
    )

    book = _create_book_with_copies(
        client, staff_headers, "9780134685991", "Effective Java", num_copies=1
    )
    b_resp = client.post(f"/borrowings/books/{book['id']}/borrow", headers=student_headers)
    borrowing_id = b_resp.json()["id"]

    # Backdate due_at by 3 days to simulate an overdue return
    import uuid
    record = db_session.get(Borrowing, uuid.UUID(borrowing_id))
    record.due_at = datetime.now(timezone.utc) - timedelta(days=3)
    db_session.commit()

    r_resp = client.post(f"/borrowings/{borrowing_id}/return", headers=student_headers)
    assert r_resp.status_code == 200
    assert r_resp.json()["fine_amount"] >= 3 * settings.FINE_PER_DAY