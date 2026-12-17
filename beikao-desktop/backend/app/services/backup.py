"""备份与恢复：结构化 JSON、SHA256 校验、恢复前快照、版本校验。"""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import BackupRecord

BACKUP_VERSION = "1.0"
EXPORT_TABLES = [
    "user_profile", "exam_target", "study_phase", "study_plan", "study_task",
    "study_record", "subject", "knowledge_point", "mastery_record",
    "mistake", "review_task", "course_material",
    "ai_conversation", "ai_plan_proposal", "ai_plan_change_log", "system_config",
    "recruitment_position",
]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def table_counts(db: Session) -> dict:
    counts = {}
    for table in EXPORT_TABLES:
        try:
            counts[table] = db.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
        except Exception:
            counts[table] = 0
    return counts


def create_backup(db: Session, kind: str = "data", target_dir: str | None = None) -> BackupRecord:
    out_dir = Path(target_dir) if target_dir else settings.BACKUP_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"beikao_{kind}_{ts}.json"
    path = out_dir / filename

    payload = {
        "app": "备考学习历程工具",
        "backup_version": BACKUP_VERSION,
        "created_at": datetime.now().isoformat(),
        "kind": kind,
        "tables": {},
    }
    inspector = inspect(db.get_bind())
    existing = set(inspector.get_table_names())
    for table in EXPORT_TABLES:
        if table not in existing:
            payload["tables"][table] = []
            continue
        rows = db.execute(text(f"SELECT * FROM {table}")).mappings().all()
        payload["tables"][table] = [dict(r) for r in rows]

    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    rec = BackupRecord(
        filename=filename, file_path=str(path), size_bytes=path.stat().st_size,
        sha256=_sha256(path), kind=kind, status="ok",
        table_counts=table_counts(db), created_at_local=datetime.now(),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def verify_backup(path: str) -> tuple[bool, str, dict]:
    p = Path(path)
    if not p.exists():
        return False, "文件不存在", {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False, "JSON 格式损坏，无法解析", {}
    version = data.get("backup_version")
    if version != BACKUP_VERSION:
        return False, f"备份版本不兼容：{version}（当前 {BACKUP_VERSION}）", {}
    if "tables" not in data or not isinstance(data["tables"], dict):
        return False, "缺少 tables 字段，不是有效备份", {}
    return True, "校验通过", {k: len(v) for k, v in data["tables"].items()}


def restore_backup(db: Session, path: str, create_snapshot: bool = True) -> dict:
    ok, msg, counts = verify_backup(path)
    if not ok:
        raise ValueError(msg)

    if create_snapshot:
        create_backup(db, kind="snapshot")

    from sqlalchemy import text
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    # 按外键依赖顺序清空
    clear_order = [
        "mastery_record", "review_task", "study_record", "study_task", "study_plan",
        "knowledge_point", "subject", "mistake", "course_material", "exam_target",
        "ai_plan_change_log", "ai_plan_proposal", "ai_conversation",
        "study_phase", "user_profile", "system_config",
        "recruitment_position",
    ]
    existing = set(inspect(db.get_bind()).get_table_names())
    for table in clear_order:
        if table in existing:
            db.execute(text(f"DELETE FROM {table}"))

    inserted = {}
    for table, rows in data["tables"].items():
        if not rows or table not in existing:
            inserted[table] = 0
            continue
        # 过滤掉可能变化的列（如 updated_at），只保留表实际列
        table_cols = {c["name"] for c in inspect(db.get_bind()).get_columns(table)}
        cols = [c for c in rows[0].keys() if c in table_cols]
        col_sql = ",".join(cols)
        placeholders = ",".join(f":{c}" for c in cols)
        for row in rows:
            values = {c: row.get(c) for c in cols}
            db.execute(text(f"INSERT INTO {table} ({col_sql}) VALUES ({placeholders})"), values)
        inserted[table] = len(rows)
    db.commit()
    return {"restored": inserted, "snapshot_created": create_snapshot}
