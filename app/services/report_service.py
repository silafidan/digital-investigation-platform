
from io import BytesIO
from datetime import datetime
from html import escape
from pathlib import Path

import reportlab

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
)
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


FONT_DIR = Path(reportlab.__file__).parent / "fonts"

pdfmetrics.registerFont(
    TTFont("Vera", str(FONT_DIR / "Vera.ttf"))
)
pdfmetrics.registerFont(
    TTFont("Vera-Bold", str(FONT_DIR / "VeraBd.ttf"))
)


def generate_evidence_report(
    evidence,
    investigation,
    custody_records,
    audit_logs,
    audit_verification,
    users,
):
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()

    normal = ParagraphStyle(
        "TurkishNormal",
        parent=styles["Normal"],
        fontName="Vera",
        fontSize=8,
        leading=11,
        wordWrap="CJK",
    )

    heading = ParagraphStyle(
        "TurkishHeading",
        parent=styles["Heading2"],
        fontName="Vera-Bold",
        fontSize=12,
        leading=16,
        spaceBefore=10,
        spaceAfter=7,
    )

    title = ParagraphStyle(
        "TurkishTitle",
        parent=styles["Title"],
        fontName="Vera-Bold",
        fontSize=17,
        alignment=TA_CENTER,
        spaceAfter=18,
    )

    user_emails = {
    user.id: user.email
    for user in users
}

    story = []

    def p(value):
        return Paragraph(
            escape(str(value if value is not None else "-")),
            normal,
        )

    def add_section(title_text, rows):
        story.append(Paragraph(title_text, heading))

        data = [
            [p("Field"), p("Value")]
        ]

        for label, value in rows:
            data.append([p(label), p(value)])

        table = Table(
            data,
            colWidths=[48 * mm, 122 * mm],
            repeatRows=1,
        )

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0),
             colors.HexColor("#DCE5EF")),
            ("GRID", (0, 0), (-1, -1),
             0.4, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))

        story.append(table)
        story.append(Spacer(1, 8))

    def format_hash(value):
        if not value:
            return "-"
        return " ".join(
            value[i:i + 8]
            for i in range(0, len(value), 8)
        )

    story.append(
        Paragraph("DIGITAL EVIDENCE REPORT", title)
    )

    story.append(p(
        "Report generated: "
        + datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    ))

    add_section("Investigation Information", [
        ("Investigation ID", investigation.id),
        ("Title", investigation.title),
        ("Status", investigation.status),
        ("Description", investigation.description),
    ])

    add_section("Evidence Information", [
        ("Evidence ID", evidence.id),
        ("File Name", evidence.file_name),
        ("Evidence Type", evidence.evidence_type),
        ("Source", evidence.source),
        ("Description", evidence.description),
        ("Content Type", evidence.content_type),
        ("File Size", f"{evidence.file_size} bytes"),
        ("SHA-256", format_hash(evidence.sha256_hash)),
        ("Uploaded At", evidence.uploaded_at),
        ("Acquired At", evidence.acquired_at),
    ])

    story.append(
        Paragraph("Chain of Custody", heading)
    )

    if custody_records:
        for index, record in enumerate(custody_records, 1):
            add_section(
                f"Custody Record {index}",
                [
                    ("Action", record.action),
                    ("Previous Custodian", user_emails.get(record.from_user_id, "Initial custody" if record.from_user_id is None else "Unknown user")),
                    ("New Custodian", user_emails.get(record.to_user_id, "Unknown user")),
                    ("Recorded By", user_emails.get(record.created_by, "Unknown user")),
                    ("Date", record.created_at),
                    ("Notes", record.notes),
                ],
            )
    else:
        story.append(p("No custody records found."))

    story.append(Paragraph("Audit Trail", heading))

    if audit_logs:
        for index, log in enumerate(audit_logs, 1):
            add_section(
                f"Audit Record {index}",
                [
                    ("Log ID", log.id),
                    ("Action", log.action),
                    ("User", user_emails.get(log.user_id, "Unknown user")),
                    ("Date", log.created_at),
                    ("Previous Hash", format_hash(log.previous_hash)),
                    ("Record Hash", format_hash(log.record_hash)),
                ],
            )
    else:
        story.append(p("No audit records found."))

    add_section("Integrity Verification", [
        ("Audit Chain Valid", audit_verification.get("is_valid")),
        ("Total Audit Records", audit_verification.get("total_records", 0)),
        ("Verified Snapshots",
         audit_verification.get("snapshot_verified_count", 0)),
        ("Legacy Records",
         audit_verification.get("legacy_record_count", 0)),
        ("Verification Message",
         audit_verification.get("message")
         or audit_verification.get("reason", "No details")),
    ])

    document.build(story)

    buffer.seek(0)
    return buffer
