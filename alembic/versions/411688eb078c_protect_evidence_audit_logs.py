"""protect evidence audit logs

Revision ID: 411688eb078c
Revises: d9cb2d813a82
Create Date: 2026-11-08 00:35:47.275296

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '411688eb078c'
down_revision: Union[str, Sequence[str], None] = 'd9cb2d813a82'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None



def upgrade() -> None:
    op.execute("""
        CREATE OR REPLACE FUNCTION prevent_audit_log_modification()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION
                'Evidence audit logs cannot be modified or deleted';
        END;
        $$ LANGUAGE plpgsql;
    """)

    op.execute("""
        CREATE TRIGGER protect_evidence_audit_logs
        BEFORE UPDATE OR DELETE
        ON evidence_audit_logs
        FOR EACH ROW
        EXECUTE FUNCTION prevent_audit_log_modification();
    """)


def downgrade() -> None:
    op.execute("""
        DROP TRIGGER IF EXISTS protect_evidence_audit_logs
        ON evidence_audit_logs;
    """)

    op.execute("""
        DROP FUNCTION IF EXISTS prevent_audit_log_modification();
    """)
