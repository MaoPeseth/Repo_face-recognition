"""Add persistent face embeddings table

Revision ID: 002_face_embeddings
Revises: 001_initial_schema
Create Date: 2026-05-29 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "002_face_embeddings"
down_revision = "001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    existing = sa.inspect(bind).get_table_names()

    if "face_embeddings" not in existing:
        op.create_table(
            "face_embeddings",
            sa.Column("key_suffix", sa.String(length=100), nullable=False),
            sa.Column("student_id", sa.String(length=50), nullable=False),
            sa.Column("name", sa.String(length=100), nullable=False),
            sa.Column("variant", sa.String(length=30), nullable=False),
            sa.Column("embedding", sa.LargeBinary(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["student_id"], ["STUDENTS_info.student_id"]),
            sa.PrimaryKeyConstraint("key_suffix"),
        )
        op.create_index(
            op.f("ix_face_embeddings_student_id"),
            "face_embeddings",
            ["student_id"],
            unique=False,
        )


def downgrade() -> None:
    bind = op.get_bind()
    existing = sa.inspect(bind).get_table_names()

    if "face_embeddings" in existing:
        op.drop_index(op.f("ix_face_embeddings_student_id"), table_name="face_embeddings")
        op.drop_table("face_embeddings")
