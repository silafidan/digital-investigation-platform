
import json
import shutil
import tempfile
from pathlib import Path

from app.services import audit_checkpoint_service

# Mevcut checkpoint dosyası
source = (
    audit_checkpoint_service.BASE_DIR
    / "audit_checkpoints"
    / "evidence_16.json"
)

if not source.exists():
    raise FileNotFoundError("Evidence 16 checkpoint not found")

with tempfile.TemporaryDirectory() as temp_dir:
    test_dir = Path(temp_dir)
    test_file = test_dir / "evidence_16.json"

    # Orijinal dosyanın geçici kopyasını oluştur
    shutil.copy2(source, test_file)

    # İmzalanmış veriyi kontrollü olarak değiştir
    document = json.loads(test_file.read_text(encoding="utf-8"))
    document["checkpoint"]["record_count"] += 1

    test_file.write_text(
        json.dumps(document, indent=4),
        encoding="utf-8"
    )

    # Doğrulama servisini geçici klasöre yönlendir
    original_dir = audit_checkpoint_service.CHECKPOINT_DIR
    audit_checkpoint_service.CHECKPOINT_DIR = test_dir

    try:
        result = audit_checkpoint_service.verify_signed_checkpoint(16)
        print("TEST RESULT:")
        print(result)
    finally:
        audit_checkpoint_service.CHECKPOINT_DIR = original_dir
