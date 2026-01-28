"""Add media image and storage usage tables

Revision ID: 3f4d8a8b9c21
Revises: fe56fa70289e
Create Date: 2026-01-28 00:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "3f4d8a8b9c21"
down_revision = "fe56fa70289e"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "media_image",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("owner_id", sa.UUID(), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=True),
        sa.Column("source_content_type", sa.String(length=100), nullable=False),
        sa.Column("source_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("source_width", sa.Integer(), nullable=False),
        sa.Column("source_height", sa.Integer(), nullable=False),
        sa.Column("normal_key", sa.String(length=1024), nullable=False),
        sa.Column("normal_content_type", sa.String(length=100), nullable=False),
        sa.Column("normal_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("normal_width", sa.Integer(), nullable=False),
        sa.Column("normal_height", sa.Integer(), nullable=False),
        sa.Column("thumb_key", sa.String(length=1024), nullable=False),
        sa.Column("thumb_content_type", sa.String(length=100), nullable=False),
        sa.Column("thumb_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("thumb_width", sa.Integer(), nullable=False),
        sa.Column("thumb_height", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_media_image_owner_id"), "media_image", ["owner_id"])
    op.create_index(op.f("ix_media_image_created_at"), "media_image", ["created_at"])

    op.create_table(
        "user_storage_usage",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column(
            "bytes_stored",
            sa.BigInteger(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "uploads_count", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column(
            "r2_class_a_ops", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column(
            "r2_class_b_ops", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id"),
    )

    op.create_table(
        "global_storage_usage",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "bytes_stored",
            sa.BigInteger(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "uploads_count", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column(
            "r2_class_a_ops", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column(
            "r2_class_b_ops", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade():
    op.drop_table("global_storage_usage")
    op.drop_table("user_storage_usage")
    op.drop_index(op.f("ix_media_image_created_at"), table_name="media_image")
    op.drop_index(op.f("ix_media_image_owner_id"), table_name="media_image")
    op.drop_table("media_image")

