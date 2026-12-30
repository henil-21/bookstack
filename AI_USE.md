# AI Use Disclosure

AI assistance (Gemini) was used as a pair-programming and documentation aid during the development of **BookStack**.

## How AI Was Used
- **Scaffolding & Boilerplate:** Drafted initial structure for FastAPI routers (`auth`, `books`, `borrowings`), Pydantic v2 schemas, JWT/bcrypt helpers in `app/core/security.py`, and dependency guards in `app/core/deps.py`.
- **Database & Migrations:** Assisted with Alembic configuration (`alembic/env.py` reading `DATABASE_URL` from `.env`) and generating an idempotent `seed.py` script for sample VIT textbooks.
- **Testing:** Drafted the initial `pytest` fixtures (`tests/conftest.py`) using in-memory SQLite and test cases covering borrowing limits, duplicate borrows, RBAC, and overdue fine calculations.
- **Debugging & Deployment:** Helped diagnose environment issues including `ModuleNotFoundError` paths (`python -m pytest`), local DNS resolution errors with Neon, missing `email-validator` in `requirements.txt` on Render, and `$PORT` configuration.
- **Documentation:** Assisted in drafting `README.md`, `DESIGN.md`, and this `AI_USE.md` file.

## Verification & Human Ownership
All code, schema changes, migrations, and configuration were run, inspected, and verified locally and on Render/Neon:
- Confirmed all 7 `pytest` tests pass (`python -m pytest -v`).
- Verified Alembic migrations (`alembic upgrade head`) and seeded data (`python seed.py`) in Neon PostgreSQL.
- Tested live endpoints and Swagger UI (`/docs`) on Render after resolving deployment errors.