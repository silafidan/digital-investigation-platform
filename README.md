# Digital Investigation Platform

A full-stack digital investigation and evidence management platform built with **FastAPI, React, PostgreSQL, and cryptographic integrity verification**.

## Overview

Digital Investigation Platform is designed to manage digital investigations and preserve the integrity, traceability, and accountability of digital evidence throughout its lifecycle.

The platform provides a structured workflow for evidence acquisition, storage, custody transfers, audit logging, integrity verification, and PDF report generation.

It combines a RESTful backend with a React-based user interface and PostgreSQL persistence.

## Key Features

- **Authentication and Access Control:** JWT-based authentication and protected API endpoints.
- **Investigation Management:** Create, list, and manage investigation records.
- **Evidence Management:** Upload, store, retrieve, and download digital evidence.
- **Evidence Metadata:** Record evidence type, source, description, and acquisition date.
- **SHA-256 Integrity Verification:** Generate and verify cryptographic hashes to detect changes to stored evidence.
- **Audit Trail:** Maintain a hash-linked history of evidence-related actions.
- **Audit Record Protection:** Database-level protections against modification and deletion of audit records.
- **Digital Signatures:** Ed25519-signed audit checkpoints for integrity verification.
- **Chain of Custody:** Record evidence acquisition and transfers between investigators.
- **Integrity Verification:** Validate audit hash chains, record snapshots, and signed checkpoints.
- **PDF Reporting:** Generate downloadable reports containing investigation, evidence, custody, audit, and integrity information.
- **Frontend Interface:** React-based interface for interacting with the platform.

## Technology Stack

| Category | Technology |
|---|---|
| Backend | Python 3.11, FastAPI |
| Frontend | React, Vite, JavaScript |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Authentication | JWT |
| Evidence Integrity | SHA-256 |
| Digital Signatures | Ed25519, Cryptography |
| PDF Generation | ReportLab |
| Object Storage | MinIO |
| ASGI Server | Uvicorn |
| Containerization | Docker, Docker Compose |
| Testing | Pytest |
| Version Control | Git, GitHub |

## System Architecture

```mermaid
flowchart TD
    A[React Frontend] --> B[FastAPI REST API]
    B --> C[Authentication and Authorization]
    B --> D[Investigation Management]
    B --> E[Evidence Management]
    E --> F[SHA-256 Integrity Verification]
    E --> G[Chain of Custody]
    E --> H[Audit Trail]
    H --> I[Hash Chain]
    I --> J[Ed25519 Signed Checkpoints]
    B --> K[PDF Report Service]
    D --> L[(PostgreSQL)]
    E --> L
    G --> L
    H --> L
    E --> M[MinIO Object Storage]
```

## Core Modules

### 1. Investigation Management
Manages investigation records and their associated evidence.

### 2. Evidence Management
Supports evidence uploads, metadata storage, retrieval, and downloads.

### 3. Evidence Integrity
Uses SHA-256 hashes to detect changes to evidence files after their reference hash has been recorded.

### 4. Audit Trail
Maintains a hash-linked record of evidence-related operations. Each audit record includes a snapshot and a cryptographic hash.

### 5. Chain of Custody
Records the initial acquisition and subsequent transfers of evidence between users, including timestamps and notes.

### 6. Signed Checkpoints
Uses Ed25519 digital signatures to protect audit checkpoint data and support verification of audit history.

### 7. PDF Reporting
Generates evidence reports containing metadata, custody history, audit records, and integrity verification results.

## Project Structure

```text
digital-investigation-platform/
├── app/
│   ├── core/
│   ├── models/
│   ├── routers/
│   ├── schemas/
│   ├── services/
│   ├── utils/
│   ├── database.py
│   └── main.py
├── alembic/
│   └── versions/
├── frontend/
│   └── src/
├── scripts/
├── tests/
├── .env.example
├── alembic.ini
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.11
- Node.js and npm
- Docker Desktop
- Git

### 1. Clone the Repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd digital-investigation-platform
```

### 2. Configure Environment Variables

Create a local `.env` file using `.env.example` as a reference.

```powershell
Copy-Item .env.example .env
```

Configure the database, storage, and authentication settings before starting the application.

Do not commit `.env`, private signing keys, or local audit checkpoints.

### 3. Start Infrastructure

```bash
docker compose up -d
```

### 4. Set Up the Backend

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Apply database migrations:

```bash
alembic upgrade head
```

Start the backend:

```bash
python -m uvicorn app.main:app --reload
```

Backend API:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

### 5. Set Up the Frontend

Open a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Use the local URL printed by Vite to access the frontend.

## Testing

Run backend tests from the project root:

```bash
python -m pytest -v
```

Compile-check Python application files:

```bash
python -m compileall app
```

Build the frontend for production:

```bash
cd frontend
npm run build
```

## Security and Integrity Considerations

- Passwords are stored as hashes rather than plaintext.
- Protected API endpoints require authentication.
- Evidence integrity is checked using SHA-256.
- Audit records are linked through cryptographic hashes.
- Database triggers and restricted application database privileges protect audit and custody records against modification and deletion.
- Ed25519 signatures are used to verify audit checkpoints.

**Important limitations:** Integrity verification establishes whether evidence has changed relative to the reference recorded by the platform. It does not independently prove the authenticity or integrity of a file before its initial acquisition. Local checkpoint files and signing keys also require stronger external protection for production deployments. The platform does not by itself establish legal admissibility.

## Development and Validation Status

| Component | Status |
|---|---|
| FastAPI backend | Implemented |
| React frontend | Implemented |
| PostgreSQL integration | Implemented |
| Authentication | Implemented |
| Investigation management | Implemented |
| Evidence management and metadata | Implemented |
| SHA-256 integrity verification | Implemented |
| Audit trail and hash chain | Implemented |
| Database-level audit protection | Implemented |
| Signed audit checkpoints | Implemented |
| Chain of Custody | Implemented |
| PDF reporting | Implemented |
| Backend automated tests | 33 passed |
| Frontend production build | Successful |

## Project Objective

The objective is to provide a structured and verifiable digital evidence management workflow that supports evidence integrity, traceability, and accountability during digital investigations.
