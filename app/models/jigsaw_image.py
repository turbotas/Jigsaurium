import hashlib
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, LargeBinary, String, event
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects import mysql

from app.db import Base


def _utcnow():
    return datetime.now(timezone.utc)


class JigsawImage(Base):
    __tablename__ = "jigsaw_images"

    id: Mapped[int] = mapped_column(primary_key=True)
    jigsaw_id: Mapped[int | None] = mapped_column(ForeignKey("jigsaws.id", ondelete="CASCADE"), nullable=True)
    tag: Mapped[str] = mapped_column(String(64), nullable=False)
    filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    image_data: Mapped[bytes] = mapped_column(LargeBinary().with_variant(mysql.LONGBLOB(), "mysql"), nullable=False)
    thumbnail_mime_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    thumbnail_data: Mapped[bytes | None] = mapped_column(
        LargeBinary().with_variant(mysql.LONGBLOB(), "mysql"), nullable=True
    )
    preview_mime_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    preview_data: Mapped[bytes | None] = mapped_column(
        LargeBinary().with_variant(mysql.LONGBLOB(), "mysql"), nullable=True
    )
    # Upload-time de-duplication hash: kept when the content is later overwritten.
    image_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # Hash of the bytes stored now, kept current by the listener below (embedding health uses it,
    # so nothing has to read every image blob to tell whether an embedding is stale).
    content_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    content_version: Mapped[int] = mapped_column(default=1, nullable=False)
    captured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    captured_at_source: Mapped[str | None] = mapped_column(String(32), nullable=True)
    captured_at_raw: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_comment: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    is_cropped: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ai_suggested_tag: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ai_suggested_rotation_degrees: Mapped[int | None] = mapped_column(nullable=True)
    ai_suggested_skew_degrees: Mapped[float | None] = mapped_column(Float, nullable=True)
    ai_suggested_corners_json: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    ai_suggestions_pending_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ai_suggested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    uploaded_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


@event.listens_for(JigsawImage.image_data, "set")
def _keep_content_sha256_current(target, value, _oldvalue, _initiator):
    target.content_sha256 = hashlib.sha256(value or b"").hexdigest()
