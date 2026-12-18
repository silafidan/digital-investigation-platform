import pytest
import uuid
from starlette.datastructures import Headers
import app.services.evidence_service as evidence_service
import app.routers.evidences as evidence_router
import hashlib
import json
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.investigation import Investigation
from app.models.evidence import Evidence
from app.models.evidence_audit_log import EvidenceAuditLog

from io import BytesIO

from fastapi import HTTPException, UploadFile

from app.services.evidence_service import (
    upload_evidence_file,
    MAX_FILE_SIZE,
)

def get_auth_headers(client, test_user):
    response = client.post(
        "/auth/login",
        json={
            "email": test_user.email,
            "password": "Test123!",
        },
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


def create_test_audit_record(db, test_user):
    # Test için bir investigation oluştur.
    investigation = Investigation(
        title="Test investigation",
        description="Audit chain test",
        created_by=test_user.id,
    )

    db.add(investigation)
    db.flush()

    # Test için bir evidence oluştur.
    evidence = Evidence(
        investigation_id=investigation.id,
        file_name="test.txt",
        storage_key="test-storage-key",
        content_type="text/plain",
        file_size=10,
        sha256_hash="a" * 64,
    )

    db.add(evidence)
    db.flush()

    # Audit kaydının verilerini hazırla.
    created_at = datetime.utcnow()

    audit_data = {
        "evidence_id": evidence.id,
        "user_id": test_user.id,
        "action": "UPLOAD",
        "details": "Test evidence uploaded",
        "ip_address": "127.0.0.1",
        "created_at": created_at.isoformat(),
        "previous_hash": None,
    }

    record_snapshot = json.dumps(
        audit_data,
        sort_keys=True,
        ensure_ascii=False,
    )

    record_hash = hashlib.sha256(
        record_snapshot.encode("utf-8")
    ).hexdigest()

    audit_log = EvidenceAuditLog(
        evidence_id=evidence.id,
        user_id=test_user.id,
        action="UPLOAD",
        details="Test evidence uploaded",
        ip_address="127.0.0.1",
        created_at=created_at,
        previous_hash=None,
        record_hash=record_hash,
        record_snapshot=record_snapshot,
    )

    db.add(audit_log)
    db.commit()
    db.refresh(audit_log)

    return evidence.id, audit_log.id


def test_snapshot_manipulation_detected(
    client,
    test_user,
    db_session,
):
    evidence_id, audit_log_id = create_test_audit_record(
        db_session,
        test_user,
    )

    # Snapshot verisini kasıtlı olarak değiştir.
    audit_log = db_session.query(EvidenceAuditLog).filter_by(
        id=audit_log_id
    ).first()

    audit_log.record_snapshot = "{}"
    db_session.commit()

    headers = get_auth_headers(client, test_user)

    response = client.get(
        f"/evidences/{evidence_id}/verify-audit-chain",
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["is_valid"] is False
    assert data["broken_at_log_id"] == audit_log_id
    assert data["reason"] == "Snapshot data mismatch"


def test_record_hash_manipulation_detected(
    client,
    test_user,
    db_session,
):
    evidence_id, audit_log_id = create_test_audit_record(
        db_session,
        test_user,
    )

    # Hash değerini kasıtlı olarak değiştir.
    audit_log = db_session.query(EvidenceAuditLog).filter_by(
        id=audit_log_id
    ).first()

    audit_log.record_hash = "0" * 64
    db_session.commit()

    headers = get_auth_headers(client, test_user)

    response = client.get(
        f"/evidences/{evidence_id}/verify-audit-chain",
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["is_valid"] is False
    assert data["broken_at_log_id"] == audit_log_id
    assert data["reason"] == "Record hash mismatch"

def create_test_investigation(db, test_user):
    investigation = Investigation(
        title="Upload test investigation",
        description="Testing evidence upload",
        created_by=test_user.id,
    )

    db.add(investigation)
    db.commit()
    db.refresh(investigation)

    return investigation.id


def test_upload_evidence_success(
    client,
    test_user,
    db_session,
    monkeypatch,
):
    investigation_id = create_test_investigation(
        db_session,
        test_user,
    )

    file_data = {
        "file_name": "test.txt",
        "storage_key": "test-upload-key",
        "content_type": "text/plain",
        "file_size": 10,
        "sha256_hash": "a" * 64,
    }

    monkeypatch.setattr(
        evidence_router,
        "upload_evidence_file",
        lambda file: file_data,
    )

    deleted_files = []

    monkeypatch.setattr(
        evidence_router,
        "delete_evidence_file",
        lambda storage_key: deleted_files.append(storage_key),
    )

    headers = get_auth_headers(client, test_user)

    response = client.post(
        f"/evidences/upload/{investigation_id}",
        headers=headers,
        files={
            "file": ("test.txt", b"test content", "text/plain")
        },
    )

    assert response.status_code == 200
    assert response.json()["storage_key"] == "test-upload-key"
    assert deleted_files == []

    evidence = db_session.query(Evidence).filter_by(
        storage_key="test-upload-key"
    ).first()

    assert evidence is not None


def test_upload_evidence_cleanup_on_audit_failure(
    client,
    test_user,
    db_session,
    monkeypatch,
):
    investigation_id = create_test_investigation(
        db_session,
        test_user,
    )

    file_data = {
        "file_name": "test.txt",
        "storage_key": "failed-upload-key",
        "content_type": "text/plain",
        "file_size": 10,
        "sha256_hash": "a" * 64,
    }

    monkeypatch.setattr(
        evidence_router,
        "upload_evidence_file",
        lambda file: file_data,
    )

    deleted_files = []

    monkeypatch.setattr(
        evidence_router,
        "delete_evidence_file",
        lambda storage_key: deleted_files.append(storage_key),
    )

    def fail_audit_log(**kwargs):
        raise RuntimeError("Simulated audit log failure")

    monkeypatch.setattr(
        evidence_router,
        "create_audit_log",
        fail_audit_log,
    )

    headers = get_auth_headers(client, test_user)

    with pytest.raises(RuntimeError):
        client.post(
            f"/evidences/upload/{investigation_id}",
            headers=headers,
            files={
                "file": ("test.txt", b"test content", "text/plain")
            },
        )

    assert deleted_files == ["failed-upload-key"]

    evidence = db_session.query(Evidence).filter_by(
        storage_key="failed-upload-key"
    ).first()

    assert evidence is None


def test_upload_succeeds_when_checkpoint_creation_fails(
    client,
    test_user,
    db_session,
    monkeypatch,
):
    investigation_id = create_test_investigation(
        db_session,
        test_user,
    )

    storage_key = f"checkpoint-failure-{uuid.uuid4().hex}"

    file_data = {
        "file_name": "checkpoint-test.txt",
        "storage_key": storage_key,
        "content_type": "text/plain",
        "file_size": 10,
        "sha256_hash": "a" * 64,
    }

    monkeypatch.setattr(
        evidence_router,
        "upload_evidence_file",
        lambda file: file_data,
    )

    deleted_files = []

    monkeypatch.setattr(
        evidence_router,
        "delete_evidence_file",
        lambda storage_key: deleted_files.append(storage_key),
    )

    monkeypatch.setattr(
        evidence_router,
        "update_audit_checkpoint",
        lambda db, evidence_id: False,
    )

    headers = get_auth_headers(client, test_user)

    response = client.post(
        f"/evidences/upload/{investigation_id}",
        headers=headers,
        files={
            "file": (
                "checkpoint-test.txt",
                b"test content",
                "text/plain",
            )
        },
    )

    assert response.status_code == 200
    assert response.json()["checkpoint_status"] == "failed"

    evidence = db_session.query(Evidence).filter_by(
    storage_key=storage_key
    ).first()

    assert evidence is not None
    assert deleted_files == []


def test_upload_evidence_cleanup_on_commit_failure(
    client,
    test_user,
    db_session,
    monkeypatch,
):
    investigation_id = create_test_investigation(
        db_session,
        test_user,
    )

    file_data = {
        "file_name": "test.txt",
        "storage_key": "commit-failed-upload-key",
        "content_type": "text/plain",
        "file_size": 10,
        "sha256_hash": "a" * 64,
    }

    monkeypatch.setattr(
        evidence_router,
        "upload_evidence_file",
        lambda file: file_data,
    )

    deleted_files = []

    monkeypatch.setattr(
        evidence_router,
        "delete_evidence_file",
        lambda storage_key: deleted_files.append(storage_key),
    )

    headers = get_auth_headers(client, test_user)

    from sqlalchemy.orm import Session

    def fail_commit(self):
        raise RuntimeError("Simulated database commit failure")

    monkeypatch.setattr(Session, "commit", fail_commit)

    with pytest.raises(RuntimeError):
        client.post(
            f"/evidences/upload/{investigation_id}",
            headers=headers,
            files={
                "file": ("test.txt", b"test content", "text/plain")
            },
        )

    assert deleted_files == ["commit-failed-upload-key"]

    evidence = db_session.query(Evidence).filter_by(
        storage_key="commit-failed-upload-key"
    ).first()

    assert evidence is None

def test_upload_rejects_files_over_50mb():
    large_file = UploadFile(
        filename="large_file.bin",
        file=BytesIO(b"x" * (MAX_FILE_SIZE + 1)),
    )

    with pytest.raises(HTTPException) as exc_info:
        upload_evidence_file(large_file)

    assert exc_info.value.status_code == 413
    assert exc_info.value.detail == "File size exceeds the 50 MB limit."    

@pytest.mark.parametrize(
    "filename, content_type",
    [
        ("document.pdf", "application/pdf"),
        ("image.png", "image/png"),
        ("archive.zip", "application/zip"),
        ("script.py", "text/x-python"),
        ("unknown.xyz", "application/x-custom"),
    ],
)
def test_upload_accepts_different_file_types(
    filename,
    content_type,
    monkeypatch,
):
    content = b"test file content"

    uploaded_objects = []

    class FakeMinioClient:
        def put_object(
            self,
            bucket_name,
            object_name,
            data,
            length,
            content_type,
        ):
            uploaded_objects.append({
                "bucket_name": bucket_name,
                "object_name": object_name,
                "content": data.read(),
                "length": length,
                "content_type": content_type,
            })

    monkeypatch.setattr(
        evidence_service,
        "minio_client",
        FakeMinioClient(),
    )

    monkeypatch.setattr(
        evidence_service,
        "create_bucket_if_not_exists",
        lambda: "digital-evidence",
    )

    upload_file = UploadFile(
        filename=filename,
        file=BytesIO(content),
        headers=Headers({
            "content-type": content_type,
        }),
    )

    result = evidence_service.upload_evidence_file(upload_file)

    assert result["file_name"] == filename
    assert result["content_type"] == content_type
    assert result["file_size"] == len(content)
    assert result["storage_key"]

    assert len(uploaded_objects) == 1
    assert uploaded_objects[0]["content"] == content
    assert uploaded_objects[0]["content_type"] == content_type    