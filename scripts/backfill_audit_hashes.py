import hashlib
import json

from sqlalchemy.orm import Session

from app.database import engine
from app.models.evidence_audit_log import EvidenceAuditLog


def calculate_record_hash(log, previous_hash):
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
        ensure_ascii=False
    )

    return hashlib.sha256(
        serialized_data.encode("utf-8")
    ).hexdigest()


def backfill_audit_hashes():
    with Session(engine) as db:
        logs = (
            db.query(EvidenceAuditLog)
            .order_by(
                EvidenceAuditLog.evidence_id.asc(),
                EvidenceAuditLog.created_at.asc(),
                EvidenceAuditLog.id.asc()
            )
            .all()
        )

        previous_hashes = {}

        for log in logs:
            previous_hash = previous_hashes.get(
                log.evidence_id
            )

            record_hash = calculate_record_hash(
                log,
                previous_hash
            )

            log.previous_hash = previous_hash
            log.record_hash = record_hash

            previous_hashes[log.evidence_id] = record_hash

        db.commit()

        print(f"{len(logs)} audit kaydı hash'lendi.")


if __name__ == "__main__":
    backfill_audit_hashes()
