"""Initial schema for a fresh Compose volume."""
from sqlalchemy import inspect, text

from src.models.account import Account
from src.models.audit import Event
from src.models.dataset import Dataset
from src.models.flow import FlowRecord, IdentityState
from src.models.review import Review
from src.models.run import Run

SCHEMA = (Account, Dataset, Run, Review, Event, FlowRecord, IdentityState)

RUN_COLUMNS = {
    "score_state": "VARCHAR(20)",
    "identity_version": "INTEGER",
    "group_map": "JSON",
}


def migrate(engine):
    tables = [model.__table__ for model in SCHEMA]
    Account.metadata.create_all(engine, tables=tables)
    existing = {column["name"] for column in inspect(engine).get_columns("runs")}
    with engine.begin() as connection:
        for name, ddl in RUN_COLUMNS.items():
            if name not in existing:
                connection.execute(text(f"ALTER TABLE runs ADD COLUMN {name} {ddl}"))
        connection.execute(text(
            "INSERT INTO identity_state (id, version) VALUES (1, 0) ON CONFLICT (id) DO NOTHING"
        ))
