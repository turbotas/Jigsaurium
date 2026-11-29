"""repair orphaned foreign key references left behind by SQLite

Revision ID: a7c3e9f1d2b4
Revises: f2a9c4e7b318
Create Date: 2026-11-29 17:00:00.000000

SQLite ignores foreign keys unless each connection enables them, so before the app turned them on
(see `app/db.py`), deleting a parent row on SQLite never applied ON DELETE SET NULL or CASCADE.
Simple Mode databases may therefore hold rows that still point at deleted parents, and with
foreign keys now enforced, updating such a row would fail. This applies the missed rule to each
orphan: SET NULL clears the column, CASCADE deletes the row. Orphans under any other rule are
left alone. MariaDB enforces foreign keys itself, so this does nothing there.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a7c3e9f1d2b4"
down_revision: Union[str, Sequence[str], None] = "f2a9c4e7b318"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Deleting an orphan can orphan its own children (CASCADE chains), so repeat until clean.
_MAX_REPAIR_PASSES = 10


def _quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _foreign_key_rules(connection, table_name):
    rules = {}
    for row in connection.exec_driver_sql(f"PRAGMA foreign_key_list({_quote(table_name)})"):
        fk_id, _seq, _parent, from_column, _to, _on_update, on_delete = row[:7]
        rule = rules.setdefault(fk_id, {"on_delete": str(on_delete or "").upper(), "columns": []})
        rule["columns"].append(from_column)
    return rules


def upgrade() -> None:
    """Upgrade schema."""
    connection = op.get_bind()
    if connection.dialect.name != "sqlite":
        return

    rules_by_table = {}
    for _ in range(_MAX_REPAIR_PASSES):
        violations = [row for row in connection.exec_driver_sql("PRAGMA foreign_key_check") if row[1] is not None]
        repaired = 0
        for table_name, row_id, _parent, fk_id in violations:
            if table_name not in rules_by_table:
                rules_by_table[table_name] = _foreign_key_rules(connection, table_name)
            rule = rules_by_table[table_name].get(fk_id)
            if rule is None:
                continue
            if rule["on_delete"] == "SET NULL":
                assignments = ", ".join(f"{_quote(column)} = NULL" for column in rule["columns"])
                connection.execute(
                    sa.text(f"UPDATE {_quote(table_name)} SET {assignments} WHERE rowid = :row_id"),
                    {"row_id": row_id},
                )
                repaired += 1
            elif rule["on_delete"] == "CASCADE":
                connection.execute(
                    sa.text(f"DELETE FROM {_quote(table_name)} WHERE rowid = :row_id"),
                    {"row_id": row_id},
                )
                repaired += 1
        if repaired == 0:
            return


def downgrade() -> None:
    """Downgrade schema."""
    # Data repair only: the orphaned references pointed at rows that no longer exist, so there is
    # nothing to restore. The schema is unchanged.
    pass
