# Digital Investigation Platform

A backend platform for managing digital investigations and digital evidence records, built with FastAPI and PostgreSQL.

## Overview

Digital Investigation Platform is a backend-focused project designed to establish a structured foundation for digital investigation management. The project focuses on REST API development, authentication, database integration, data persistence, and database schema management.

The current implementation includes a FastAPI application, PostgreSQL integration, SQLAlchemy-based database models, and Alembic migrations. The backend is being developed incrementally with an emphasis on maintainability and reliable data handling.

## Features

- **REST API:** Backend endpoints developed with FastAPI.
- **Authentication:** Authentication functionality integrated into the backend.
- **Investigation Management:** Foundation for managing investigation records.
- **Database Integration:** PostgreSQL integration for persistent data storage.
- **ORM:** SQLAlchemy for database models and database interaction.
- **Database Migrations:** Alembic for version-controlled schema changes.
- **Containerized Database:** Docker Compose for running the PostgreSQL development environment.
- **Health Check:** An endpoint for checking API availability.

## Technology Stack

| Category | Technology |
|---|---|
| Language | Python 3.11 |
| Backend Framework | FastAPI |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| ASGI Server | Uvicorn |
| Containerization | Docker, Docker Compose |
| Version Control | Git, GitHub |

## System Architecture

The following diagram illustrates the current backend architecture and its main components.

```mermaid
flowchart TD
    A[API Client] --> B[FastAPI Application]
    B --> C[Authentication]
    C --> D[API Endpoints]
    D --> E[SQLAlchemy ORM]
    E --> F[(PostgreSQL Database)]
    G[Alembic Migrations] --> F
    H[Docker Compose] -. manages .-> F
```

## Database Schema Management

SQLAlchemy models define the application's database structure, while Alembic manages schema changes through versioned migrations.

The `users` table has been created and verified in the database.

```mermaid
erDiagram
    USERS {
        int id PK
    }
```

*Note: The diagram shows only the verified primary-key field and is not a complete representation of the user model.*

## Request Lifecycle

The following diagram describes the general flow of a backend request.

```mermaid
flowchart TD
    A[Incoming HTTP Request] --> B[FastAPI]
    B --> C{Authentication}
    C -->|Valid| D[Endpoint Logic]
    C -->|Invalid| E[Authentication Error]
    D --> F[Database Operations]
    F --> G[(PostgreSQL)]
    G --> H[HTTP Response]
    E --> H
```

## Project Structure

The project is organized around the API application, database configuration, data models, and migration system.

```text
digital-investigation-platform/
├── app/
│   ├── main.py
│   ├── database.py
│   └── models/
│       └── user.py
├── alembic/
├── alembic.ini
├── docker-compose.yml
├── requirements.txt
└── .gitignore
```

## Getting Started

### Prerequisites

- Python 3.11
- Docker Desktop
- Git

### 1. Clone the Repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd <YOUR_PROJECT_DIRECTORY>
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Start PostgreSQL

Start Docker Desktop, then run:

```bash
docker compose up -d
```

Ensure that the database connection settings in your local environment match the PostgreSQL configuration in `docker-compose.yml`.

### 5. Apply Database Migrations

```bash
alembic upgrade head
```

### 6. Start the API

```bash
uvicorn app.main:app --reload
```

The API will be available at:

`http://127.0.0.1:8000`

Interactive API documentation is available at:

`http://127.0.0.1:8000/docs`

## Development Status

**Status: In Progress**

| Component | Status |
|---|---|
| FastAPI application | Implemented |
| PostgreSQL connection | Configured |
| SQLAlchemy integration | Implemented |
| Alembic migration setup | Implemented |
| Users table migration | Created and verified |
| Authentication | Implemented |
| Investigation management | Under development |
| Extended data model and investigation workflows | Planned |

## Project Goals

The project aims to develop a maintainable backend foundation for digital investigation workflows, with an emphasis on:

- RESTful API design
- Authentication and structured data handling
- Relational database modeling
- Database schema versioning and migrations
- Containerized development environments
- Reliable persistence of investigation records

The architecture will evolve as additional investigation-related models, endpoints, and workflows are implemented.
