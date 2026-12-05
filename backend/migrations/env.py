from alembic import context
from sqlalchemy import create_engine
from app.config import settings
from app.db import Base
import app.models  # noqa: register tables

def run():
    if context.is_offline_mode():
        context.configure(url=settings.db_url, target_metadata=Base.metadata, literal_binds=True)
        with context.begin_transaction(): context.run_migrations()
    else:
        with create_engine(settings.db_url).connect() as c:
            context.configure(connection=c, target_metadata=Base.metadata)
            with context.begin_transaction(): context.run_migrations()
run()
