# BookStack — Design & Architecture

## 1. Problem Scope & Core Entities
BookStack models a university library where multiple physical copies share the same bibliographic record. Instead of storing a mutable `available_count` integer directly on `books` (which easily drifts under concurrent writes), inventory is normalized into four tables:

- **`users`**: Stores account details, `password_hash` (bcrypt), `role` (`student` | `staff` | `admin`), optional `reg_number`, and `department`.
- **`books`**: Title-level metadata (`isbn`, `title`, `author`, `publisher`, `department`, `course_code`, `edition`, `published_year`).
- **`book_copies`**: Individual physical units (`barcode`, `shelf_location`, `status`: `available` | `borrowed` | `maintenance` | `lost`) linked to `books.id`.
- **`borrowings`**: Transaction ledger linking `user_id` and `copy_id` with `borrowed_at`, `due_at`, nullable `returned_at`, and `fine_amount`.

Live `total_copies` and `available_copies` counts are computed dynamically from `book_copies`, keeping availability strictly consistent with the underlying physical state.

## 2. Authentication & Authorization
- Passwords are hashed with **bcrypt** via `passlib`.
- Stateless **JWT** tokens (`HS256`) carry `sub` (user UUID) and `role`, expiring after `ACCESS_TOKEN_EXPIRE_MINUTES`.
- `app/core/deps.py` centralizes access control into two FastAPI dependencies:
  - `get_current_user`: Validates bearer token, parses UUID, and loads the user.
  - `require_staff`: Enforces `staff` or `admin` role, returning `403 Forbidden` otherwise.
- Returning a book is permitted only for the original borrower or `staff`/`admin`.

## 3. Concurrency-Safe Borrowing
During peak exam weeks, two students can request the last copy of a textbook at the same moment. To prevent double-issuing:
1. `borrow_book` checks active borrow count against `MAX_ACTIVE_BORROWS` (`400 Bad Request` if exceeded).
2. Checks that the user does not already hold an active loan for the same `book_id` (`409 Conflict`).
3. Queries one available copy using **row-level locking** (`SELECT ... FOR UPDATE`). On PostgreSQL (Neon), the second concurrent transaction blocks until the first commits, then sees `status = 'borrowed'` and cleanly returns `409 Conflict` instead of double-booking the copy.

## 4. Automated Overdue Fines
On return (`POST /borrowings/{borrowing_id}/return`):
- Both `due_at` and `returned_at` are normalized to timezone-aware UTC timestamps.
- If `returned_at > due_at`, overdue duration is rounded up to whole days (`ceil`) and multiplied by `FINE_PER_DAY` (default `5` per day).
- Returns are idempotent-guarded: attempting to return an already-returned record returns `409 Conflict`.

## 5. Testing Strategy & Trade-offs
- **In-memory SQLite (`StaticPool`)** in `tests/conftest.py` overrides `get_db`, allowing fast, deterministic `pytest` runs with zero external network dependencies.
- **Trade-off:** SQLite does not enforce PostgreSQL's `FOR UPDATE` row locking syntax identically, so concurrency safety is verified by design on PostgreSQL (Neon) while business rules, status codes, and fine math are verified in `pytest`.
- **Deployment:** Hosted on Render with Neon pooled PostgreSQL (`postgresql+psycopg://...?sslmode=require`). Schema migrations are managed explicitly with Alembic (`alembic upgrade head`).