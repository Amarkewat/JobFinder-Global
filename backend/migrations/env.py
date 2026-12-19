from alembic import context
from backend.app.database import Base, engine
from backend.app import models  # noqa: F401


def migrate(connection=None):
    options = dict(target_metadata=Base.metadata, render_as_batch=True)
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
        migrate(connection)
