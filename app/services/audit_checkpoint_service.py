
import base64
import json
from datetime import datetime, timezone
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization


# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

PRIVATE_KEY_PATH = BASE_DIR / ".secrets" / "audit_ed25519_private.pem"
PUBLIC_KEY_PATH = BASE_DIR / ".secrets" / "audit_ed25519_public.pem"

CHECKPOINT_DIR = BASE_DIR / "audit_checkpoints"


def _canonical_json(data: dict) -> bytes:
    """Convert data to deterministic JSON bytes."""
    return json.dumps(
        data,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":")
    ).encode("utf-8")


def _load_private_key():
    with open(PRIVATE_KEY_PATH, "rb") as key_file:
        return serialization.load_pem_private_key(
            key_file.read(),
            password=None
        )


def _load_public_key():
    with open(PUBLIC_KEY_PATH, "rb") as key_file:
        return serialization.load_pem_public_key(key_file.read())


def create_signed_checkpoint(
    evidence_id: int,
    record_hash: str,
    record_count: int
) -> dict:
    """Create and digitally sign an audit chain checkpoint."""

    if not record_hash:
        raise ValueError("record_hash cannot be empty")

    checkpoint = {
        "schema_version": 1,
        "evidence_id": evidence_id,
        "record_hash": record_hash,
        "record_count": record_count,
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    private_key = _load_private_key()

    signature = private_key.sign(_canonical_json(checkpoint))

    checkpoint_document = {
        "checkpoint": checkpoint,
        "signature": base64.b64encode(signature).decode("ascii")
    }

    CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)

    checkpoint_path = CHECKPOINT_DIR / f"evidence_{evidence_id}.json"
    temp_path = checkpoint_path.with_suffix(".tmp")

    temp_path.write_text(
        json.dumps(checkpoint_document, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    temp_path.replace(checkpoint_path)

    return checkpoint_document


def verify_signed_checkpoint(evidence_id: int) -> dict:
    """Verify the digital signature of a stored checkpoint."""

    checkpoint_path = CHECKPOINT_DIR / f"evidence_{evidence_id}.json"

    if not checkpoint_path.exists():
        return {
            "is_valid": False,
            "message": "Checkpoint not found"
        }

    try:
        checkpoint_document = json.loads(
            checkpoint_path.read_text(encoding="utf-8")
        )

        checkpoint = checkpoint_document["checkpoint"]
        signature = base64.b64decode(
            checkpoint_document["signature"],
            validate=True
        )

        if checkpoint["evidence_id"] != evidence_id:
            raise ValueError("Evidence ID mismatch")

        public_key = _load_public_key()

        public_key.verify(
            signature,
            _canonical_json(checkpoint)
        )

        return {
            "is_valid": True,
            "evidence_id": evidence_id,
            "record_hash": checkpoint["record_hash"],
            "record_count": checkpoint["record_count"],
            "message": "Checkpoint signature verified successfully"
        }

    except InvalidSignature:
        return {
            "is_valid": False,
            "message": "Checkpoint signature is invalid"
        }

    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        return {
            "is_valid": False,
            "message": f"Checkpoint verification failed: {exc}"
        }
