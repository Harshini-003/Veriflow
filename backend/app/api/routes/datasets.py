"""Universal CSV dataset upload, profiling, dynamic scoring/training, and export routes."""

from __future__ import annotations

from pathlib import Path
import csv
import io
import logging
from threading import BoundedSemaphore
from starlette.concurrency import run_in_threadpool
from typing import Any
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response, StreamingResponse
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.csv_safety import spreadsheet_safe
from app.core.security import get_current_user
from app.db.connection import get_db
from app.db.models import AuditEvent, DatasetBatchRow, User
from app.db.repository import (
    get_dataset_batch,
    get_or_create_settings,
    list_dataset_batches,
    query_dataset_batch_rows,
    save_dataset_batch,
)
from app.ml.dataset_analyzer import (
    MAX_CSV_BYTES,
    analyze_uploaded_csv,
    generate_sample_template_csv,
    profile_dataframe,
    read_csv_bytes,
)


router = APIRouter(prefix="/api/datasets", tags=["Universal CSV Studio"])
_analysis_slots = BoundedSemaphore(2)
logger = logging.getLogger(__name__)


def safe_filename(name: str | None) -> str:
    filename = Path((name or "dataset.csv").replace("\\", "/")).name
    return "".join(character for character in filename if character.isprintable())[:200] or "dataset.csv"


async def read_upload(file: UploadFile) -> bytes:
    try:
        if not safe_filename(file.filename).lower().endswith(".csv"):
            raise HTTPException(status_code=415, detail="Upload a CSV file.")
        if file.size is not None and file.size > MAX_CSV_BYTES:
            raise HTTPException(status_code=413, detail="CSV exceeds the upload size limit.")
        content = await file.read(MAX_CSV_BYTES + 1)
        if len(content) > MAX_CSV_BYTES:
            raise HTTPException(status_code=413, detail="CSV exceeds the upload size limit.")
        return content
    finally:
        await file.close()


@router.post("/profile")
async def profile_uploaded_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Profile an uploaded CSV's schema, missing %, preview rows, and target candidates."""
    raw_bytes = await read_upload(file)
    try:
        df = await run_in_threadpool(read_csv_bytes, raw_bytes)
        profile = await run_in_threadpool(profile_dataframe, df)
        profile["filename"] = safe_filename(file.filename)
        return profile
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/upload-analyze")
async def upload_and_analyze_csv(
    file: UploadFile = File(...),
    mode: str = Form(default="auto"),
    target_column: str | None = Form(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Run batch scoring, custom supervised auto-training, or unlabeled anomaly detection on any CSV."""
    raw_bytes = await read_upload(file)
    cfg = get_or_create_settings(db)
    clean_target = target_column.strip() if target_column and target_column.strip() else None

    if not _analysis_slots.acquire(blocking=False):
        raise HTTPException(status_code=429, detail="CSV analysis is busy. Try again shortly.")
    try:
        batch_summary, row_records = await run_in_threadpool(
            analyze_uploaded_csv,
            raw_bytes=raw_bytes,
            filename=safe_filename(file.filename),
            mode=mode,
            target_column=clean_target,
            medium_threshold=cfg.medium_threshold,
            high_threshold=cfg.high_threshold,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        _analysis_slots.release()

    save_dataset_batch(db, batch_summary, row_records, analyst_id=current_user.id)
    batch_summary.pop("scored_csv_path", None)
    return {
        **batch_summary,
        "rows": row_records[:250],
        "total_rows": len(row_records),
    }


@router.get("/templates/{template_name}")
def download_sample_template(template_name: str) -> StreamingResponse:
    """Download sample Credit Card or Retail Billing CSV templates for testing."""
    try:
        filename, csv_text = generate_sample_template_csv(template_name)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return StreamingResponse(
        iter([csv_text]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/history")
def get_upload_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict[str, Any]]:
    """List previously analyzed CSV batches."""
    batches = list_dataset_batches(db, current_user.id, limit=20)
    return [
        {
            "batch_id": b.batch_id,
            "filename": b.filename,
            "execution_mode": b.execution_mode,
            "row_count": b.row_count,
            "flagged_count": b.flagged_count,
            "avg_risk_score": b.avg_risk_score,
            "max_risk_score": b.max_risk_score,
            "model_used": b.model_used,
            "created_at": b.created_at.isoformat(),
        }
        for b in batches
    ]


@router.get("/{batch_id}/export")
def export_scored_batch_csv(
    batch_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StreamingResponse:
    """Download the full scored CSV results for a completed batch."""
    batch = get_dataset_batch(db, batch_id, current_user.id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found.")
    export_dir = (get_settings().data_processed_dir / "batches").resolve()
    csv_path = (export_dir / f"{batch.batch_id}.csv").resolve()
    if not csv_path.is_relative_to(export_dir) or not csv_path.is_file():
        raise HTTPException(status_code=404, detail="Scored CSV file missing on disk.")

    def export_rows():
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        with csv_path.open(encoding="utf-8", newline="") as stream:
            for row in csv.reader(stream):
                writer.writerow(spreadsheet_safe(value) for value in row)
                yield buffer.getvalue()
                buffer.seek(0)
                buffer.truncate()

    return StreamingResponse(
        export_rows(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="veriflow_{batch.batch_id}.csv"'},
    )


@router.delete("/{batch_id}", status_code=204)
def delete_owned_batch(
    batch_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    batch = get_dataset_batch(db, batch_id, current_user.id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found.")

    export_dir = (get_settings().data_processed_dir / "batches").resolve()
    export_file = export_dir / f"{batch.batch_id}.csv"
    db.execute(delete(DatasetBatchRow).where(DatasetBatchRow.batch_id == batch.batch_id))
    db.add(AuditEvent(actor_id=current_user.id, action="dataset.deleted", resource="dataset",
                      resource_id=batch.batch_id))
    db.delete(batch)
    db.commit()
    if export_file.resolve().is_relative_to(export_dir):
        try:
            export_file.unlink(missing_ok=True)
        except OSError:
            logger.warning("Dataset export cleanup failed after deletion.")
    return Response(status_code=204)


@router.get("/{batch_id}")
def get_batch_details(
    batch_id: str,
    risk_tier: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=150, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Fetch batch summary and filtered rows for a stored dataset batch."""
    batch = get_dataset_batch(db, batch_id, current_user.id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found.")
    rows, total = query_dataset_batch_rows(
        db=db,
        batch_id=batch_id,
        risk_tier=risk_tier,
        search=search,
        limit=limit,
        offset=offset,
    )
    return {
        "batch_id": batch.batch_id,
        "filename": batch.filename,
        "execution_mode": batch.execution_mode,
        "row_count": batch.row_count,
        "flagged_count": batch.flagged_count,
        "avg_risk_score": batch.avg_risk_score,
        "max_risk_score": batch.max_risk_score,
        "max_risk_amount": batch.max_risk_amount,
        "model_used": batch.model_used,
        "target_column": batch.target_column,
        "schema_profile": batch.schema_profile_json,
        "metrics": batch.metrics_json,
        "global_drivers": batch.global_shap_json,
        "histogram": batch.histogram_json,
        "total_rows": total,
        "rows": [
            {
                "row_index": r.row_index,
                "row_identifier": r.row_identifier,
                "amount_value": r.amount_value,
                "risk_score": r.risk_score,
                "decision": r.decision,
                "risk_tier": r.risk_tier,
                "row_payload": r.row_payload_json,
                "top_drivers": r.shap_drivers_json,
                "plain_english_explanation": r.plain_english_explanation,
            }
            for r in rows
        ],
    }
