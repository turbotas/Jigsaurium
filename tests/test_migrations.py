from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config as AlembicConfig
from sqlalchemy import create_engine, inspect, text


@pytest.mark.functional
def test_alembic_upgrade_and_downgrade_smoke(tmp_path):
    repo_root = Path(__file__).resolve().parents[1]
    db_path = tmp_path / "migration_smoke.db"

    alembic_cfg = AlembicConfig(str(repo_root / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(repo_root / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite+pysqlite:///{db_path.as_posix()}")

    command.upgrade(alembic_cfg, "head")

    engine = create_engine(f"sqlite+pysqlite:///{db_path.as_posix()}")
    inspector = inspect(engine)
    assert "users" in inspector.get_table_names()
    assert "roles" in inspector.get_table_names()
    assert "jigsaws" in inspector.get_table_names()

    with engine.connect() as connection:
        role_names = [
            row[0]
            for row in connection.execute(
                text("SELECT name FROM roles WHERE name IN ('administrator', 'borrower', 'member') ORDER BY name")
            )
        ]
    assert role_names == ["administrator", "borrower", "member"]

    command.downgrade(alembic_cfg, "base")

    inspector = inspect(engine)
    assert "users" not in inspector.get_table_names()
    engine.dispose()


@pytest.mark.functional
def test_alembic_upgrade_fails_fast_when_database_url_is_implicit(monkeypatch):
    repo_root = Path(__file__).resolve().parents[1]

    monkeypatch.setenv("DATABASE_URL", "")

    alembic_cfg = AlembicConfig(str(repo_root / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(repo_root / "migrations"))

    with pytest.raises(RuntimeError, match="Alembic is targeting in-memory SQLite"):
        command.upgrade(alembic_cfg, "head")


@pytest.mark.functional
def test_sqlite_orphaned_foreign_key_repair_migration(tmp_path):
    # Before foreign keys were enabled on SQLite, deleting a parent left children pointing at it.
    # The repair migration applies the missed ON DELETE rule: SET NULL clears, CASCADE deletes (chained).
    import sqlite3

    repo_root = Path(__file__).resolve().parents[1]
    db_path = tmp_path / "orphan_repair.db"
    alembic_cfg = AlembicConfig(str(repo_root / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(repo_root / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite+pysqlite:///{db_path.as_posix()}")
    command.upgrade(alembic_cfg, "f2a9c4e7b318")

    now = "2026-01-01 00:00:00"
    connection = sqlite3.connect(db_path)
    try:
        connection.execute("INSERT INTO users (id, email, created_at, updated_at) VALUES (1, 'a@example.test', ?, ?)", (now, now))
        connection.execute("INSERT INTO jigsaws (id, status, created_at, updated_at) VALUES (1, 'available', ?, ?)", (now, now))
        # Diary entry whose source image (77) was deleted: SET NULL.
        connection.execute(
            "INSERT INTO jigsaw_diary_entries (id, jigsaw_id, completed_at, created_at, updated_at, created_by_user_id, source_image_id)"
            " VALUES (1, 1, ?, ?, ?, 1, 77)",
            (now, now, now),
        )
        # Image whose jigsaw (99) was deleted: CASCADE, which in turn orphans its embedding: CASCADE.
        connection.execute(
            "INSERT INTO jigsaw_images (id, jigsaw_id, tag, mime_type, image_data, created_at, content_version, is_cropped,"
            " ai_suggestions_pending_review) VALUES (10, 99, 'Box', 'image/png', x'00', ?, 1, 0, 0)",
            (now,),
        )
        connection.execute(
            "INSERT INTO image_embeddings (id, image_id, model_key, vector_json, vector_dim, source_content_sha256, created_at,"
            " updated_at) VALUES (1, 10, 'm', '[]', 0, 'x', ?, ?)",
            (now, now),
        )
        connection.commit()
    finally:
        connection.close()

    command.upgrade(alembic_cfg, "head")

    engine = create_engine(f"sqlite+pysqlite:///{db_path.as_posix()}")
    try:
        with engine.connect() as connection:
            assert connection.execute(text("SELECT source_image_id FROM jigsaw_diary_entries WHERE id = 1")).scalar_one() is None
            assert connection.execute(text("SELECT COUNT(*) FROM jigsaw_images")).scalar_one() == 0
            assert connection.execute(text("SELECT COUNT(*) FROM image_embeddings")).scalar_one() == 0
            assert connection.execute(text("SELECT COUNT(*) FROM jigsaws")).scalar_one() == 1
            assert list(connection.exec_driver_sql("PRAGMA foreign_key_check")) == []
    finally:
        engine.dispose()


@pytest.mark.functional
def test_content_sha256_migration_backfills_existing_images(tmp_path):
    # Embedding health compares this column instead of re-reading every image's bytes.
    import hashlib
    import sqlite3

    repo_root = Path(__file__).resolve().parents[1]
    db_path = tmp_path / "content_sha.db"
    alembic_cfg = AlembicConfig(str(repo_root / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(repo_root / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite+pysqlite:///{db_path.as_posix()}")
    command.upgrade(alembic_cfg, "a7c3e9f1d2b4")

    now = "2026-01-01 00:00:00"
    connection = sqlite3.connect(db_path)
    try:
        for image_id, data in ((1, b"first image"), (2, b"second image")):
            connection.execute(
                "INSERT INTO jigsaw_images (id, tag, mime_type, image_data, image_sha256, created_at, content_version,"
                " is_cropped, ai_suggestions_pending_review) VALUES (?, 'Box', 'image/png', ?, 'dedupe', ?, 1, 0, 0)",
                (image_id, data, now),
            )
        connection.commit()
    finally:
        connection.close()

    command.upgrade(alembic_cfg, "b5d1e8c3f7a2")
    engine = create_engine(f"sqlite+pysqlite:///{db_path.as_posix()}")
    try:
        with engine.connect() as connection:
            rows = dict(connection.execute(text("SELECT id, content_sha256 FROM jigsaw_images")).all())
            assert rows == {1: hashlib.sha256(b"first image").hexdigest(), 2: hashlib.sha256(b"second image").hexdigest()}
            # The upload-time de-duplication hash is left alone.
            assert connection.execute(text("SELECT image_sha256 FROM jigsaw_images WHERE id = 1")).scalar_one() == "dedupe"
    finally:
        engine.dispose()

    command.downgrade(alembic_cfg, "a7c3e9f1d2b4")
    engine = create_engine(f"sqlite+pysqlite:///{db_path.as_posix()}")
    try:
        assert "content_sha256" not in {column["name"] for column in inspect(engine).get_columns("jigsaw_images")}
    finally:
        engine.dispose()
