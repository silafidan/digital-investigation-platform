
from io import BytesIO
import hashlib
import json

from fastapi import (
    APIRouter,
    Depends,
    UploadFile,
    File,
    HTTPException,
    Request,
)
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.database import settings
from app.core.security import get_current_user

from app.models.investigation import Investigation
from app.models.evidence import Evidence
from app.models.evidence_audit_log import EvidenceAuditLog

from app.services.evidence_service import (
    upload_evidence_file,
    verify_evidence_integrity,
)
from app.services.minio_service import delete_evidence_file
from app.services.minio_service import minio_client
from datetime import datetime

from urllib.parse import quote
router = APIRouter(
    prefix="/evidences",
    tags=["Evidences"]
)


def create_audit_log(
    db: Session,
    evidence_id: int,
    user_id: int,
    action: str,
    request: Request,
    details: str | None = None,
):
    # Aynı delile ait son audit kaydını bul
    last_log = (
        db.query(EvidenceAuditLog)
        .filter(EvidenceAuditLog.evidence_id == evidence_id)
        .order_by(
            EvidenceAuditLog.created_at.desc(),
            EvidenceAuditLog.id.desc()
        )
        .first()
    )

    previous_hash = last_log.record_hash if last_log else None

    ip_address = request.client.host if request.client else None
    created_at = datetime.utcnow()

    # Hash üretilecek veriyi hazırla
    audit_data = {
        "evidence_id": evidence_id,
        "user_id": user_id,
        "action": action,
        "details": details,
        "ip_address": ip_address,
        "created_at": created_at.isoformat(),
        "previous_hash": previous_hash,
    }
    record_snapshot = json.dumps(
        audit_data,
        sort_keys=True,
        ensure_ascii=False
    )

    # SHA-256 hash hesapla
    serialized_data = json.dumps(
        audit_data,
        sort_keys=True,
        ensure_ascii=False
    )

    record_hash = hashlib.sha256(
    serialized_data.encode("utf-8")
    ).hexdigest()

    audit_log = EvidenceAuditLog(
        evidence_id=evidence_id,
        user_id=user_id,
        action=action,
        details=details,
        ip_address=ip_address,
        created_at=created_at,
        previous_hash=previous_hash,
        record_hash=record_hash,
        record_snapshot=record_snapshot,
    )

    db.add(audit_log)


import logging

logger = logging.getLogger(__name__)


@router.post("/upload/{investigation_id}")
def upload_evidence(
    investigation_id: int,
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    investigation = db.query(Investigation).filter(
        Investigation.id == investigation_id,
        Investigation.created_by == current_user.id
    ).first()

    if not investigation:
        raise HTTPException(
            status_code=404,
            detail="Investigation not found"
        )

    file_data = upload_evidence_file(file)

    try:
        evidence = Evidence(
            investigation_id=investigation_id,
            file_name=file_data["file_name"],
            storage_key=file_data["storage_key"],
            content_type=file_data["content_type"],
            file_size=file_data["file_size"],
            sha256_hash=file_data["sha256_hash"],
        )

        db.add(evidence)
        db.flush()

        create_audit_log(
            db=db,
            evidence_id=evidence.id,
            user_id=current_user.id,
            action="UPLOAD",
            request=request,
            details=f"File uploaded: {evidence.file_name}",
        )

        db.commit()

    except Exception:
        db.rollback()

        try:
            delete_evidence_file(file_data["storage_key"])
        except Exception:
            logger.exception(
                "Failed to clean up uploaded evidence from MinIO."
            )

        raise

    db.refresh(evidence)

    return evidence


@router.get("/{evidence_id}")
def get_evidence(
    evidence_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    evidence = (
        db.query(Evidence)
        .join(Investigation)
        .filter(
            Evidence.id == evidence_id,
            Investigation.created_by == current_user.id
        )
        .first()
    )

    if not evidence:
        raise HTTPException(
            status_code=404,
            detail="Evidence not found"
        )

    return evidence



@router.get("/{evidence_id}/download")
def download_evidence(
    evidence_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    evidence = (
        db.query(Evidence)
        .join(Investigation)
        .filter(
            Evidence.id == evidence_id,
            Investigation.created_by == current_user.id
        )
        .first()
    )

    if not evidence:
        raise HTTPException(
            status_code=404,
            detail="Evidence not found"
        )

    try:
        minio_response = minio_client.get_object(
            settings.MINIO_BUCKET_NAME,
            evidence.storage_key
        )
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail="Evidence storage is temporarily unavailable."
        ) from error

    try:
        create_audit_log(
            db=db,
            evidence_id=evidence.id,
            user_id=current_user.id,
            action="DOWNLOAD",
            request=request,
            details=f"Download initiated: {evidence.file_name}",
        )

        db.commit()

    except Exception as error:
        db.rollback()

        try:
            minio_response.close()
        finally:
            minio_response.release_conn()

        raise HTTPException(
            status_code=500,
            detail="Download operation could not be recorded."
        ) from error

    def file_iterator():
        try:
            for chunk in minio_response.stream(
                amt=1024 * 1024
            ):
                yield chunk

        finally:
            minio_response.close()
            minio_response.release_conn()

    encoded_filename = quote(
        evidence.file_name,
        safe=""
    )

    return StreamingResponse(
        file_iterator(),
        media_type=evidence.content_type or "application/octet-stream",
        headers={
            "Content-Disposition": (
                f"attachment; filename=\"download\"; "
                f"filename*=UTF-8''{encoded_filename}"
            ),
            "Content-Length": str(evidence.file_size),
            "X-Content-Type-Options": "nosniff",
        }
    )



@router.post("/{evidence_id}/verify")
def verify_evidence(
    evidence_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    evidence = (
        db.query(Evidence)
        .join(Investigation)
        .filter(
            Evidence.id == evidence_id,
            Investigation.created_by == current_user.id
        )
        .first()
    )

    if not evidence:
        raise HTTPException(
            status_code=404,
            detail="Evidence not found"
        )

    try:
        result = verify_evidence_integrity(
            storage_key=evidence.storage_key,
            expected_hash=evidence.sha256_hash
        )

        status = (
            "valid" if result["is_valid"] else "compromised"
        )

        create_audit_log(
            db=db,
            evidence_id=evidence.id,
            user_id=current_user.id,
            action="VERIFY",
            request=request,
            details=f"Integrity verification result: {status}",
        )

        db.commit()

        return {
            "evidence_id": evidence.id,
            "file_name": evidence.file_name,
            "integrity_status": status,
            "is_valid": result["is_valid"],
            "expected_hash": result["expected_hash"],
            "actual_hash": result["actual_hash"],
        }

    except Exception as error:
        db.rollback()

        create_audit_log(
            db=db,
            evidence_id=evidence.id,
            user_id=current_user.id,
            action="VERIFY_FAILED",
            request=request,
            details="Integrity verification could not be completed.",
        )

        db.commit()

        raise HTTPException(
            status_code=500,
            detail="Evidence verification failed"
        ) from error
@router.get("/{evidence_id}/audit-logs")
def get_evidence_audit_logs(
    evidence_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    evidence = (
        db.query(Evidence)
        .join(Investigation)
        .filter(
            Evidence.id == evidence_id,
            Investigation.created_by == current_user.id
        )
        .first()
    )

    if not evidence:
        raise HTTPException(
            status_code=404,
            detail="Evidence not found"
        )

    logs = (
        db.query(EvidenceAuditLog)
        .filter(
            EvidenceAuditLog.evidence_id == evidence_id
        )
        .order_by(EvidenceAuditLog.created_at.asc())
        .all()
    )

    return [
    {
        "id": log.id,
        "evidence_id": log.evidence_id,
        "user_id": log.user_id,
        "action": log.action,
        "details": log.details,
        "ip_address": log.ip_address,
        "created_at": log.created_at,
        "previous_hash": log.previous_hash,
        "record_hash": log.record_hash,
        "record_snapshot": log.record_snapshot,
    }
    for log in logs
]


@router.get("/{evidence_id}/verify-audit-chain")

def verify_audit_chain(
    evidence_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    evidence = (
        db.query(Evidence)
        .join(Investigation)
        .filter(
            Evidence.id == evidence_id,
            Investigation.created_by == current_user.id,
        )
        .first()
    )

    if not evidence:
        raise HTTPException(
            status_code=404,
            detail="Evidence not found",
        )

    logs = (
        db.query(EvidenceAuditLog)
        .filter(EvidenceAuditLog.evidence_id == evidence_id)
        .order_by(
            EvidenceAuditLog.created_at.asc(),
            EvidenceAuditLog.id.asc(),
        )
        .all()
    )

    previous_hash = None
    snapshot_verified_count = 0
    legacy_record_count = 0

    for log in logs:

        if log.previous_hash != previous_hash:
            return {
                "is_valid": False,
                "broken_at_log_id": log.id,
                "reason": "Previous hash mismatch",
            }

        audit_data = {
            "evidence_id": log.evidence_id,
            "user_id": log.user_id,
            "action": log.action,
            "details": log.details,
            "ip_address": log.ip_address,
            "created_at": log.created_at.isoformat(),
            "previous_hash": previous_hash,
        }

        serialized_data = json.dumps(
            audit_data,
            sort_keys=True,
            ensure_ascii=False,
        )

        if log.record_snapshot is not None:
            try:
                snapshot_data = json.loads(log.record_snapshot)
            except json.JSONDecodeError:
                return {
                    "is_valid": False,
                    "broken_at_log_id": log.id,
                    "reason": "Invalid snapshot JSON",
                }

            if snapshot_data != audit_data:
                return {
                    "is_valid": False,
                    "broken_at_log_id": log.id,
                    "reason": "Snapshot data mismatch",
                }

            hash_source = log.record_snapshot
            snapshot_verified_count += 1

        else:
            # Eski kayıtlar için geriye dönük uyumluluk.
            hash_source = serialized_data
            legacy_record_count += 1

        expected_hash = hashlib.sha256(
            hash_source.encode("utf-8")
        ).hexdigest()

        if log.record_hash != expected_hash:
            return {
                "is_valid": False,
                "broken_at_log_id": log.id,
                "reason": "Record hash mismatch",
            }

        previous_hash = log.record_hash

    return {
        "is_valid": True,
        "evidence_id": evidence_id,
        "total_records": len(logs),
        "snapshot_verified_count": snapshot_verified_count,
        "legacy_record_count": legacy_record_count,
        "message": "Audit chain and snapshots verified successfully",
    }
