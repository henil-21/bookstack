# AI Use Disclosure

AI assistance (Gemini) was used as a pair-programming tool during the development of **BookStack**—similar to looking up documentation or bouncing ideas off a senior developer. All architectural choices, environment setup, database provisioning, debugging on real infrastructure, testing, and deployment were executed and verified by me.

## What I Built, Decided, and Owned
- **Problem Framing & Architecture:** Defined the university library domain model—separating title-level `books` from physical `book_copies` rather than storing a mutable counter, enforcing role-based access (`student`, `staff`, `admin`), and setting borrowing rules (`MAX_ACTIVE_BORROWS`, `LOAN_DURATION_DAYS`, `FINE_PER_DAY`).
- **Database Selection & Provisioning:** Pivoted from Supabase to **Neon** (serverless PostgreSQL, pooled connection) after hitting project limits, configured `.env` credentials securely, and kept production secrets out of Git.
- **Schema Migrations & Seeding:** Initialized Alembic (`alembic init alembic`), diagnosed an unapplied migration error when `seed.py` hit `relation "users" does not exist`, ran `alembic upgrade head`, and populated Neon with VIT-specific textbook records and demo accounts.
- **Local & Cloud Debugging:**
  - Diagnosed and bypassed a network-level DNS failure preventing `psycopg` from reaching Neon by isolating the issue on a personal hotspot.
  - Resolved `pytest` module resolution (`ModuleNotFoundError: No module named 'app'`) by running with `python -m pytest -v`.
  - Fixed a local Uvicorn startup issue caused by Render-only `$PORT` syntax.
  - Identified and fixed a failed Render deployment (`dep-dcqai388v5cc738j65hg`) caused by missing `email-validator` in `requirements.txt` for Pydantic's `EmailStr`.
- **Verification & Deployment:** Executed the full 7-test `pytest` suite locally, pushed clean commits to GitHub, configured Render environment variables and build/start commands, and verified live endpoints and RBAC behavior directly in Swagger UI (`/docs`).

## How AI Assisted
- **Boilerplate Acceleration:** Generated initial drafts for FastAPI routers (`auth`, `books`, `borrowings`), Pydantic v2 schemas, JWT/bcrypt helpers, and `pytest` fixture scaffolding.
- **Second-Pair-of-Eyes Debugging:** Helped interpret Python/SQLAlchemy tracebacks and double-check Render build/start configuration.
- **Documentation Formatting:** Assisted in structuring `README.md`, `DESIGN.md`, and this `AI_USE.md`.

## Summary
AI sped up typing boilerplate and formatting docs, while I owned the system design decisions, cloud infrastructure (Neon + Render), troubleshooting across local/network/deployment layers, and end-to-end verification.