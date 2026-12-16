from io import BytesIO
import hashlib
import json
import logging
from datetime import datetime
from fastapi import (
    APIRouter,
    Depends,
    UploadFile,
    File,
    Form,
    HTTPException,
    Request,
)
from app.models.evidence_custody import EvidenceCustodyRecord
from app.models.user import User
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
from app.services.report_service import generate_evidence_report
from app.services.minio_service import delete_evidence_file
from app.services.minio_service import minio_client
from app.services.audit_checkpoint_service import (
    create_signed_checkpoint,
    verify_signed_checkpoint,
)
from datetime import datetime
from app.schemas.evidence_custody import (
    EvidenceCustodyCreate,
    EvidenceCustodyResponse,
)

from urllib.parse import quote
router = APIRouter(
    prefix="/evidences",
    tags=["Evidences"]
)

logger = logging.getLogger(__name__)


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


def update_audit_checkpoint(db: Session, evidence_id: int):
    """Create a signed checkpoint from the latest committed audit state."""

    try:

        evidence = (
            db.query(Evidence)
            .filter(Evidence.id == evidence_id)
            .with_for_update()
            .first()
        )

        if evidence is None:
            raise ValueError("Evidence not found")
        last_log = (
            db.query(EvidenceAuditLog)
            .filter(EvidenceAuditLog.evidence_id == evidence_id)
            .order_by(
                EvidenceAuditLog.created_at.desc(),
                EvidenceAuditLog.id.desc()
            )
            .first()
        )

        if last_log is None:
            raise ValueError("No audit records found for this evidence")

        record_count = (
            db.query(EvidenceAuditLog)
            .filter(EvidenceAuditLog.evidence_id == evidence_id)
            .count()
        )

        create_signed_checkpoint(
            evidence_id=evidence_id,
            record_hash=last_log.record_hash,
            record_count=record_count
        )

        db.commit()

        return True

    except Exception:
        logger.exception(
            "Failed to update audit checkpoint for evidence_id=%s",
            evidence_id
        )

        db.rollback()
        return False




@router.post("/upload/{investigation_id}")
def upload_evidence(
    investigation_id: int,
    request: Request,
    file: UploadFile = File(...),
    evidence_type: str | None = Form(None),
    source: str | None = Form(None),
    description: str | None = Form(None),
    acquired_at: datetime | None = Form(None),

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
            evidence_type=evidence_type,
            source=source,
            description=description,
            acquired_at=acquired_at,
        )

        db.add(evidence)
        db.flush()


        custody_record = EvidenceCustodyRecord(
           evidence_id=evidence.id,
           from_user_id=None,
           to_user_id=current_user.id,
           action="ACQUIRED",
           notes="Initial custody recorded upon evidence upload.",
           created_by=current_user.id,
        )

        db.add(custody_record)

        create_audit_log(
           db=db,
           evidence_id=evidence.id,
           user_id=current_user.id,
           action="CUSTODY_ACQUIRED",
           request=request,
           details="Initial custody recorded upon evidence upload.",
        )

        create_audit_log(
            db=db,
            evidence_id=evidence.id,
            user_id=current_user.id,
            action="UPLOAD",
            request=request,
            details=f"File uploaded: {evidence.file_name}",
        )

        db.commit()

        checkpoint_created = update_audit_checkpoint(db, evidence.id)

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
    checkpoint_status = "valid" if checkpoint_created else "failed"

    evidence_data = {
       column.name: getattr(evidence, column.name)
       for column in Evidence.__table__.columns
    }

    evidence_data["checkpoint_status"] = checkpoint_status

    return evidence_data


@router.get("/statistics")
def get_evidence_statistics(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    evidences = (
        db.query(Evidence)
        .join(Investigation)
        .filter(Investigation.created_by == current_user.id)
        .all()
    )

    verified = 0
    failed = 0
    pending = 0

    for evidence in evidences:
        last_log = (
            db.query(EvidenceAuditLog)
            .filter(
                EvidenceAuditLog.evidence_id == evidence.id,
                EvidenceAuditLog.action.in_(
                    ["VERIFY", "VERIFY_FAILED"]
                ),
            )
            .order_by(
                EvidenceAuditLog.created_at.desc(),
                EvidenceAuditLog.id.desc(),
            )
            .first()
        )

        if last_log is None:
            pending += 1
        elif last_log.action == "VERIFY_FAILED":
            failed += 1
        elif last_log.details and "valid" in last_log.details:
            verified += 1
        else:
            failed += 1

    return {
        "total": len(evidences),
        "verified": verified,
        "pending": pending,
        "failed": failed,
    }

@router.get("/")
def get_all_evidences(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    evidences = (
        db.query(Evidence)
        .join(Investigation)
        .filter(Investigation.created_by == current_user.id)
        .order_by(Evidence.uploaded_at.desc())
        .all()
    )

    return [
        {
            "id": evidence.id,
            "investigation_id": evidence.investigation_id,
            "file_name": evidence.file_name,
            "content_type": evidence.content_type,
            "file_size": evidence.file_size,
            "sha256_hash": evidence.sha256_hash,
            "uploaded_at": evidence.uploaded_at,
        }
        for evidence in evidences
    ]



@router.get("/audit-logs")
def get_all_audit_logs(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    logs = (
        db.query(
            EvidenceAuditLog,
            Evidence.file_name,
            Evidence.investigation_id,
        )
        .join(
            Evidence,
            Evidence.id == EvidenceAuditLog.evidence_id,
        )
        .join(
            Investigation,
            Investigation.id == Evidence.investigation_id,
        )
        .filter(
            Investigation.created_by == current_user.id
        )
        .order_by(
            EvidenceAuditLog.created_at.desc(),
            EvidenceAuditLog.id.desc(),
        )
        .all()
    )

    return [
        {
            "id": log.id,
            "evidence_id": log.evidence_id,
            "file_name": file_name,
            "investigation_id": investigation_id,
            "user_id": log.user_id,
            "action": log.action,
            "details": log.details,
            "ip_address": log.ip_address,
            "created_at": log.created_at,
            "previous_hash": log.previous_hash,
            "record_hash": log.record_hash,
            "record_snapshot": log.record_snapshot,
        }
        for log, file_name, investigation_id in logs
    ]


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
        .with_for_update(of=Evidence)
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

        update_audit_checkpoint(db, evidence.id)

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
        .with_for_update(of=Evidence)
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

        update_audit_checkpoint(db, evidence.id)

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

        evidence = (
            db.query(Evidence)
            .filter(Evidence.id == evidence_id)
            .with_for_update()
            .first()
        )

        if evidence is None:
            raise HTTPException(
                status_code=404,
                detail="Evidence not found"
            )

        create_audit_log(
            db=db,
            evidence_id=evidence.id,
            user_id=current_user.id,
            action="VERIFY_FAILED",
            request=request,
            details="Integrity verification could not be completed.",
        )

        db.commit()

        update_audit_checkpoint(db, evidence.id)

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

            # Signed checkpoint verification
    checkpoint_result = verify_signed_checkpoint(evidence_id)

    if not checkpoint_result["is_valid"]:
        return {
            "is_valid": False,
            "evidence_id": evidence_id,
            "reason": "Checkpoint verification failed",
            "checkpoint_message": checkpoint_result["message"],
        }

    if not logs:
        return {
            "is_valid": False,
            "evidence_id": evidence_id,
            "reason": "No audit records found",
        }

    if checkpoint_result["record_count"] != len(logs):
        return {
            "is_valid": False,
            "evidence_id": evidence_id,
            "reason": "Checkpoint record count mismatch",
            "checkpoint_record_count": checkpoint_result["record_count"],
            "actual_record_count": len(logs),
        }

    if checkpoint_result["record_hash"] != logs[-1].record_hash:
        return {
            "is_valid": False,
            "evidence_id": evidence_id,
            "reason": "Checkpoint record hash mismatch",
        }

    return {
        "is_valid": True,
        "evidence_id": evidence_id,
        "total_records": len(logs),
        "snapshot_verified_count": snapshot_verified_count,
        "legacy_record_count": legacy_record_count,
        "message": "Audit chain and snapshots verified successfully",
    }

@router.post(
    "/{evidence_id}/custody",
    response_model=EvidenceCustodyResponse,
    status_code=201,
)
def create_evidence_custody_record(
    evidence_id: int,
    payload: EvidenceCustodyCreate,
    request: Request,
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
        .with_for_update(of=Evidence)
        .first()
    )

    if not evidence:
        raise HTTPException(
            status_code=404,
            detail="Evidence not found",
        )

    latest_record = (
        db.query(EvidenceCustodyRecord)
        .filter(EvidenceCustodyRecord.evidence_id == evidence_id)
        .order_by(
            EvidenceCustodyRecord.created_at.desc(),
            EvidenceCustodyRecord.id.desc(),
        )
        .first()
    )

    if latest_record is None:
        if payload.action != "ACQUIRED":
            raise HTTPException(
                status_code=400,
                detail="The first custody event must be ACQUIRED",
            )
        from_user_id = None
    else:
        if payload.action == "ACQUIRED":
            raise HTTPException(
                status_code=400,
                detail="ACQUIRED can only be used for the first custody event",
            )

        from_user_id = latest_record.to_user_id

        if from_user_id == payload.to_user_id:
            raise HTTPException(
                status_code=400,
                detail="The recipient is already the current custodian",
            )

    recipient = (
        db.query(User)
        .filter(User.id == payload.to_user_id)
        .first()
    )

    if not recipient:
        raise HTTPException(
            status_code=404,
            detail="Recipient user not found",
        )

    custody_record = EvidenceCustodyRecord(
        evidence_id=evidence_id,
        from_user_id=from_user_id,
        to_user_id=payload.to_user_id,
        action=payload.action,
        notes=payload.notes,
        created_by=current_user.id,
    )

    db.add(custody_record)

    audit_details = (
        f"Custody action: {payload.action}; "
        f"from_user_id: {from_user_id}; "
        f"to_user_id: {payload.to_user_id}"
    )

    create_audit_log(
        db=db,
        evidence_id=evidence_id,
        user_id=current_user.id,
        action=f"CUSTODY_{payload.action}",
        request=request,
        details=audit_details,
    )

    try:
        db.commit()
        db.refresh(custody_record)
    except Exception:
        db.rollback()
        logger.exception("Failed to create custody record")
        raise HTTPException(
            status_code=500,
            detail="Could not create custody record",
        )

    update_audit_checkpoint(db, evidence_id)

    return custody_record


@router.get(
    "/{evidence_id}/custody",
    response_model=list[EvidenceCustodyResponse],
)
def get_evidence_custody_records(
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

    records = (
        db.query(EvidenceCustodyRecord)
        .filter(
            EvidenceCustodyRecord.evidence_id == evidence_id
        )
        .order_by(
            EvidenceCustodyRecord.created_at.asc(),
            EvidenceCustodyRecord.id.asc(),
        )
        .all()
    )

    return records


@router.get("/{evidence_id}/report")
def download_evidence_report(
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

    investigation = (
        db.query(Investigation)
        .filter(Investigation.id == evidence.investigation_id)
        .first()
    )

    custody_records = (
        db.query(EvidenceCustodyRecord)
        .filter(EvidenceCustodyRecord.evidence_id == evidence_id)
        .order_by(
            EvidenceCustodyRecord.created_at.asc(),
            EvidenceCustodyRecord.id.asc(),
        )
        .all()
    )

    audit_logs = (
        db.query(EvidenceAuditLog)
        .filter(EvidenceAuditLog.evidence_id == evidence_id)
        .order_by(
            EvidenceAuditLog.created_at.asc(),
            EvidenceAuditLog.id.asc(),
        )
        .all()
    )

    audit_verification = verify_audit_chain(
        evidence_id=evidence_id,
        db=db,
        current_user=current_user,
    )

    users = db.query(User).all()

    pdf_buffer = generate_evidence_report(
        evidence=evidence,
        investigation=investigation,
        custody_records=custody_records,
        audit_logs=audit_logs,
        audit_verification=audit_verification,
        users=users,
    )

    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="evidence_report_{evidence_id}.pdf"'
            )
        },
    )
