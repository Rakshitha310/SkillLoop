"""Add optional session price to posts and a payments table (simulated payments)

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-11
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("posts") as batch:
        batch.add_column(sa.Column("price", sa.Numeric(8, 2)))
    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("session_request_id", sa.Integer(), sa.ForeignKey("session_requests.id"), nullable=False,
                  unique=True),
        sa.Column("amount", sa.Numeric(8, 2), nullable=False),
        sa.Column("method", sa.String(10), nullable=False),
        sa.Column("card_brand", sa.String(20)),
        sa.Column("card_last4", sa.String(4)),
        sa.Column("paypal_email", sa.String(120)),
        sa.Column("reference", sa.String(20), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("payments")
    with op.batch_alter_table("posts") as batch:
        batch.drop_column("price")
