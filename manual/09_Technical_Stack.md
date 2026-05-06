# eToro Project: Technical Stack "The MySQL Iron Architect"

## 1. Backend Core
- **Framework:** FastAPI (High-performance, async-first Python framework).
- **Database:** MySQL (Relational standard).
- **Driver:** `pymysql` (Python-MySQL connectivity).
- **ORM:** SQLModel (Unified Pydantic + SQLAlchemy model definition).
- **Migrations:** Alembic (Database version control).

## 2. Frontend Interface
- **Framework:** Angular v18+ (Professional modular architecture).
- **Styling:** Tailwind CSS (Modern utility-first CSS).

## 3. Administration & Performance
- **Admin Panel:** SQLAdmin (FastAPI-integrated dashboard for MySQL).
- **High-Performance Layer:** Rust (via PyO3 + Maturin) for computationally intensive trading logic.

## 4. Quality Standards
- **Test Coverage Requirement:** 100% (Strict enforcement via CI/CD).
- **Primary Branch:** `master`.
- **Infrastructure:** Docker-ready for MySQL 8.x.
