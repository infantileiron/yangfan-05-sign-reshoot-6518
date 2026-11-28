"""Flow record intake and score re-verification against current identification."""

from fastapi import HTTPException
from sqlalchemy import select

from src.business.identity import contaminated
from src.business.profile import PROFILE
from src.config.settings import Session
from src.constants.workflow import Score, Stage
from src.models.flow import FlowRecord, IdentityState
from src.models.run import Run
from src.schemas.resources import flow_view
from src.services.audit import record
from src.utils.csv_data import parse_csv

PAGE = 200


def lock_state(db):
    """Take the identity row lock so intake and run finalizing stay serialized."""
    state = db.get(IdentityState, 1, with_for_update=True)
    if state is None:
        state = IdentityState(id=1, version=0)
        db.add(state)
        db.flush()
    return state


def mapping_of(records):
    """Latest record per photo wins: the log may correct an earlier entry."""
    mapping = {}
    for entry in records:
        mapping[entry.sample_id] = entry.sign_id
    return mapping


def current_mapping(db):
    return mapping_of(db.scalars(select(FlowRecord).order_by(FlowRecord.seq)))


def list_flows():
    with Session() as db:
        records = db.scalars(select(FlowRecord).order_by(FlowRecord.seq.desc())).all()
        state = db.get(IdentityState, 1)
        return {
            "version": state.version if state else 0,
            "count": len(records),
            "signs": len({record.sign_id for record in records}),
            "photos": len({record.sample_id for record in records}),
            "records": [flow_view(record) for record in records[:PAGE]],
        }


def reverify(db, mapping, actor):
    """Invalidate usable scores whose stored cohorts split a physical sign."""
    invalidated = []
    runs = db.scalars(select(Run).where(
        Run.status == Stage.SUCCEEDED.value, Run.score_state == Score.USABLE.value,
    )).all()
    for run in runs:
        if run.group_map and contaminated(run.group_map, mapping):
            run.score_state = Score.INVALID.value
            record(db, actor, "run_invalidated", run.id)
            invalidated.append(run.id)
    return invalidated


def import_records(name, contents, author):
    try:
        rows = parse_csv(contents, PROFILE["flow_columns"], unique="record_id")
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    seen_signs = {}
    for line, row in enumerate(rows, start=2):
        known = seen_signs.setdefault(row["sample_id"], row["sign_id"])
        if known != row["sign_id"]:
            raise HTTPException(422, f"第 {line} 行照片 {row['sample_id']} 在同批补录中认到两块牌。")
    with Session.begin() as db:
        state = lock_state(db)
        by_record = {
            record.record_id: record
            for record in db.scalars(select(FlowRecord).order_by(FlowRecord.seq))
        }
        created = 0
        skipped = 0
        for line, row in enumerate(rows, start=2):
            known = by_record.get(row["record_id"])
            if known is not None:
                if (known.sign_id, known.sample_id, known.station) != (row["sign_id"], row["sample_id"], row["station"]):
                    raise HTTPException(422, f"第 {line} 行流转号 {row['record_id']} 与已录内容不一致。")
                skipped += 1
                continue
            db.add(FlowRecord(**row, batch=name, author=author))
            created += 1
        invalidated = []
        if created:
            db.flush()
            state.version += 1
            invalidated = reverify(db, current_mapping(db), author)
            record(db, author, "flows_imported", name)
        return {
            "name": name, "created": created, "skipped": skipped,
            "version": state.version, "invalidated": invalidated,
        }
