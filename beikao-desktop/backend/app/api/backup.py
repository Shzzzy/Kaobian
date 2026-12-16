"""备份恢复接口。"""
from __future__ import annotations

from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models import BackupRecord
from app.services.backup import create_backup, verify_backup, restore_backup

router = APIRouter(prefix="/backup", tags=["备份恢复"])


@router.post("", status_code=201)
def backup(kind: str = "data", target_dir: str | None = None, db: Session = Depends(get_db)):
    rec = create_backup(db, kind, target_dir)
    return {"id": rec.id, "filename": rec.filename, "path": rec.file_path,
            "size_bytes": rec.size_bytes, "sha256": rec.sha256,
            "table_counts": rec.table_counts}


@router.get("")
def list_backups(db: Session = Depends(get_db)):
    items = db.query(BackupRecord).order_by(BackupRecord.id.desc()).limit(50).all()
    return [{"id": x.id, "filename": x.filename, "path": x.file_path,
             "size_bytes": x.size_bytes, "kind": x.kind, "status": x.status,
             "created_at": x.created_at_local.isoformat() if x.created_at_local else None}
            for x in items]


@router.post("/verify")
def verify(payload: dict):
    path = payload.get("path")
    if not path:
        raise HTTPException(400, "缺少 path")
    ok, msg, counts = verify_backup(path)
    return {"valid": ok, "message": msg, "table_counts": counts}


@router.post("/import")
async def import_file(file: UploadFile = File(...)):
    """上传备份文件到本机备份目录，返回路径供校验/恢复。"""
    settings.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename or "backup.json").name
    path = settings.BACKUP_DIR / f"imported_{safe_name}"
    content = await file.read()
    path.write_bytes(content)
    ok, msg, counts = verify_backup(str(path))
    return {"path": str(path), "valid": ok, "message": msg, "table_counts": counts}


@router.post("/restore")
def restore(payload: dict, db: Session = Depends(get_db)):
    path = payload.get("path")
    if not path:
        raise HTTPException(400, "缺少 path")
    try:
        return restore_backup(db, path, create_snapshot=payload.get("snapshot", True))
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/status")
def backup_status(db: Session = Depends(get_db)):
    last = db.query(BackupRecord).order_by(BackupRecord.id.desc()).first()
    return {
        "last_backup_at": last.created_at_local.isoformat() if last and last.created_at_local else None,
        "backup_count": db.query(BackupRecord).count(),
        "backup_dir": str(settings.BACKUP_DIR),
    }
