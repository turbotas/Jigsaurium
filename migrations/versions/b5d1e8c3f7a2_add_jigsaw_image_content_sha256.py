"""add jigsaw_images.content_sha256 (hash of the current stored bytes)

Revision ID: b5d1e8c3f7a2
Revises: a7c3e9f1d2b4
Create Date: 2026-12-01 23:30:00.000000

`image_sha256` is the upload-time de-duplication hash and is deliberately kept when an image's
content is overwritten. Embedding health needs the hash of the bytes stored now, and computing it
by reading every image blob on each diagnostics request made the admin page (and the SPA start-up
that waited for it) take many seconds. This stores that hash once; the model keeps it current.

On MariaDB the backfill runs inside the database (SHA2), so no image bytes leave the server.
"""

from hashlib import sha256
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b5d1e8c3f7a2"
down_revision: Union[str, Sequence[str], None] = "a7c3e9f1d2b4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("jigsaw_images", sa.Column("content_sha256", sa.String(length=64), nullable=True))

    connection = op.get_bind()
    if connection.dialect.name in {"mysql", "mariadb"}:
        connection.execute(sa.text("UPDATE jigsaw_images SET content_sha256 = LOWER(SHA2(image_data, 256))"))
        return

    # Other databases (SQLite in Simple Mode and tests): one row at a time, so memory stays small.
    image_ids = [row[0] for row in connection.execute(sa.text("SELECT id FROM jigsaw_images")).fetchall()]
    for image_id in image_ids:
        image_data = connection.execute(
            sa.text("SELECT image_data FROM jigsaw_images WHERE id = :image_id"), {"image_id": image_id}
        ).scalar()
        connection.execute(
            sa.text("UPDATE jigsaw_images SET content_sha256 = :digest WHERE id = :image_id"),
            {"digest": sha256(image_data or b"").hexdigest(), "image_id": image_id},
        )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("jigsaw_images", "content_sha256")
