"""Profiles, closing listings, proposed times and reports (Phase 1 FR-04, FR-07, FR-13, FR-20)

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-17
"""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("name", sa.String(80), nullable=False, server_default=""))
        batch.add_column(sa.Column("city", sa.String(80), nullable=False, server_default=""))
        batch.add_column(sa.Column("bio", sa.String(500)))
        batch.add_column(sa.Column("skills_offered", sa.String(300)))
        batch.add_column(sa.Column("skills_wanted", sa.String(300)))
    with op.batch_alter_table("posts") as batch:
        batch.add_column(sa.Column("is_open", sa.Boolean(), nullable=False, server_default=sa.true()))
    with op.batch_alter_table("session_requests") as batch:
        batch.add_column(sa.Column("proposed_time", sa.String(100)))
    op.create_table(
        "reports",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("post_id", sa.Integer(), sa.ForeignKey("posts.id"), nullable=False),
        sa.Column("reporter_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("reason", sa.String(500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("post_id", "reporter_id", name="uq_reports_post_reporter"),
    )
    op.create_index("ix_reports_post_id", "reports", ["post_id"])
    op.create_index("ix_reports_reporter_id", "reports", ["reporter_id"])


def downgrade():
    op.drop_table("reports")
    with op.batch_alter_table("session_requests") as batch:
        batch.drop_column("proposed_time")
    with op.batch_alter_table("posts") as batch:
        batch.drop_column("is_open")
    with op.batch_alter_table("users") as batch:
        for col in ("skills_wanted", "skills_offered", "bio", "city", "name"):
            batch.drop_column(col)
