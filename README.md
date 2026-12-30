# BookStack API

A concurrency-safe FastAPI backend for a university library system (built for VIT Vellore's Central Library workflow), featuring JWT authentication, role-based access control (`student`, `staff`, `admin`), physical copy tracking, automated overdue fine calculation, and Alembic migrations on PostgreSQL.

## Live Demo
- **Swagger UI:** `https://bookstack-pmf1.onrender.com/docs`
- **Health Check:** `https://bookstack-pmf1.onrender.com/`

## Tech Stack
- **Framework:** FastAPI + Uvicorn
- **ORM & Migrations:** SQLAlchemy 2.0 + Alembic
- **Database:** PostgreSQL (Neon serverless, pooled connection)
- **Validation & Auth:** Pydantic v2 (`email-validator`), `python-jose` (JWT), `passlib[bcrypt]`
- **Testing:** `pytest` + FastAPI `TestClient` (in-memory SQLite)

## Features
- **Authentication & RBAC:** Register, login with JWT bearer tokens, and profile lookup (`/auth/me`). Staff/admin-only routes enforce role checks (`403 Forbidden` for students).
- **Catalogue & Copy Management:** Separate `books` (title-level metadata) and `book_copies` (physical barcodes, shelf locations, status) with live `total_copies` and `available_copies` counts.
- **Search & Filtering:** Filter books by query (`?q=` matching title, author, or ISBN), `?department=`, `?course_code=`, and `?available_only=true`.
- **Concurrency-Safe Borrowing:** Uses `SELECT ... FOR UPDATE` inside a database transaction so two students cannot simultaneously claim the last physical copy.
- **Borrowing Constraints & Fines:** Enforces max active borrows (`MAX_ACTIVE_BORROWS`), prevents duplicate active loans of the same title, and automatically calculates overdue fines (`FINE_PER_DAY`) on return.

## API Overview

| Group | Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- | :--- |
| Health | `GET` | `/` | Public | Service health check |
| Auth | `POST` | `/auth/register` | Public | Register a student, staff, or admin account |
| Auth | `POST` | `/auth/login` | Public | Authenticate and receive a JWT access token |
| Auth | `GET` | `/auth/me` | Authenticated | Return current user profile |
| Books | `GET` | `/books` | Public | List/search books with live copy counts |
| Books | `GET` | `/books/{book_id}` | Public | Book details with all physical copies |
| Books | `POST` | `/books` | Staff / Admin | Create a new book record |
| Books | `PATCH` | `/books/{book_id}` | Staff / Admin | Update book metadata |
| Copies | `POST` | `/books/{book_id}/copies` | Staff / Admin | Add a physical copy with barcode & shelf |
| Copies | `PATCH` | `/books/copies/{copy_id}` | Staff / Admin | Update copy shelf location or status |
| Borrowings | `POST` | `/borrowings/books/{book_id}/borrow` | Authenticated | Borrow an available physical copy |
| Borrowings | `POST` | `/borrowings/{borrowing_id}/return` | Borrower / Staff | Return a copy and compute any overdue fine |
| Borrowings | `GET` | `/borrowings/me` | Authenticated | List current user's borrowings (`?active_only=`) |
| Borrowings | `GET` | `/borrowings` | Staff / Admin | List all borrowings (`?active_only=`) |

## Local Setup

```bash
# 1. Clone and create virtual environment
git clone [https://github.com/henil-21/bookstack.git](https://github.com/henil-21/bookstack.git)
cd bookstack
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables
cp .env.example .env
# Edit .env with your DATABASE_URL (postgresql+psycopg://...) and SECRET_KEY

# 4. Run migrations & seed sample VIT data
alembic upgrade head
python seed.py

# 5. Start the API server
uvicorn app.main:app --reload --port 8000