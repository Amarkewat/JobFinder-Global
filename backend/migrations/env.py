from alembic import context
from backend.app.database import Base, engine
from backend.app import models  # noqa: F401


def include_name(name, type_, parent_names):
    # SQLite manages FTS virtual tables and their shadow tables.
    return type_ != "table" or not (name == "job_fts" or name.startswith("job_fts_"))


def migrate(connection=None):
    options = dict(target_metadata=Base.metadata, render_as_batch=True, include_name=include_name)
    if connection is None:
        context.configure(url=engine.url, literal_binds=True, **options)
    else:
        context.configure(connection=connection, **options)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    migrate()
else:
    with engine.connect() as connection:
        # SQLite batch rebuilds of parent tables would otherwise cascade
        # DELETEs to child records. Keep enforcement on all app connections.
        raw = connection.connection.driver_connection
        raw.execute("PRAGMA foreign_keys=OFF")
        try:
            with connection.begin():
                migrate(connection)
                if connection.exec_driver_sql("PRAGMA foreign_key_check").first():
                    raise ValueError("Migration would leave dangling references")
        finally:
            raw.execute("PRAGMA foreign_keys=ON")
