"""Owner-scoped investigation workflow and authorized audit views."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_admin
from app.db.connection import get_db
from app.db.models import AuditEvent, InvestigationCase, TransactionAudit, User, utc_now

router = APIRouter(prefix="/api", tags=["Investigations"])


class NewCase(BaseModel):
    transaction_row_id: int = Field(gt=0)
    priority: Literal["NORMAL", "HIGH", "URGENT"] = "NORMAL"


class CaseUpdate(BaseModel):
    status: Literal["OPEN", "IN_REVIEW", "RESOLVED"]
    priority: Literal["NORMAL", "HIGH", "URGENT"] | None = None
    outcome: Literal["CONFIRMED_FRAUD", "LEGITIMATE"] | None = None
    note: str | None = Field(default=None, max_length=2000)
    assignee_id: int | None = Field(default=None, gt=0)


def case_summary(case: InvestigationCase, txn: TransactionAudit) -> dict:
    return {
        "id": case.id, "transaction_row_id": txn.id, "transaction_id": txn.transaction_id,
        "risk_score": txn.risk_score, "assignee_id": case.assignee_id, "status": case.status,
        "priority": case.priority, "outcome": case.outcome, "updated_at": case.updated_at,
    }


@router.get("/cases/queue")
def flagged_queue(
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    query = select(TransactionAudit).where(
        TransactionAudit.decision.in_(("REVIEW", "BLOCK")),
        ~select(InvestigationCase.id).where(
            InvestigationCase.transaction_row_id == TransactionAudit.id
        ).exists(),
    )
    if user.role != "Admin":
        query = query.where(TransactionAudit.analyst_id == user.id)
    rows = db.scalars(query.order_by(TransactionAudit.created_at.desc()).limit(limit))
    return [{"transaction_row_id": row.id, "transaction_id": row.transaction_id,
             "risk_score": row.risk_score, "created_at": row.created_at} for row in rows]


@router.get("/cases")
def list_cases(
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    query = select(InvestigationCase, TransactionAudit).join(TransactionAudit)
    if user.role != "Admin":
        query = query.where(InvestigationCase.assignee_id == user.id)
    return [case_summary(case, txn) for case, txn in db.execute(
        query.order_by(InvestigationCase.updated_at.desc(), InvestigationCase.id.desc())
        .offset(offset).limit(limit)
    )]


@router.post("/cases", status_code=201)
def open_case(payload: NewCase, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    txn = db.get(TransactionAudit, payload.transaction_row_id)
    if txn is None or (user.role != "Admin" and txn.analyst_id != user.id):
        raise HTTPException(404, "Transaction not found.")
    if txn.decision not in {"REVIEW", "BLOCK"}:
        raise HTTPException(422, "Choose a flagged transaction.")
    case = InvestigationCase(transaction_row_id=txn.id, assignee_id=user.id, priority=payload.priority)
    db.add(case)
    try:
        db.flush()
        db.add(AuditEvent(actor_id=user.id, action="case.created", resource="case", resource_id=str(case.id)))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A case already exists for this transaction.") from None
    return case_summary(case, txn)


@router.patch("/cases/{case_id}")
def update_case(
    case_id: int, payload: CaseUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user),
) -> dict:
    case = db.scalar(select(InvestigationCase).where(InvestigationCase.id == case_id).with_for_update())
    if case is None or (user.role != "Admin" and case.assignee_id != user.id):
        raise HTTPException(404, "Case not found.")
    if (payload.status == "RESOLVED") != (payload.outcome is not None):
        raise HTTPException(422, "A confirmed outcome is required exactly when resolving a case.")
    if payload.assignee_id is not None:
        if user.role != "Admin":
            raise HTTPException(403, "Only an administrator can reassign a case.")
        assignee = db.get(User, payload.assignee_id)
        if assignee is None or not assignee.is_active:
            raise HTTPException(422, "Select an active assignee.")
        case.assignee_id = assignee.id
    txn = db.get(TransactionAudit, case.transaction_row_id)
    details = {"previous_status": case.status, "status": payload.status,
               "previous_outcome": case.outcome, "outcome": payload.outcome}
    if payload.note and payload.note.strip():
        details["note"] = payload.note.strip()
    case.status = payload.status
    case.outcome = payload.outcome
    case.priority = payload.priority or case.priority
    case.updated_at = utc_now()
    db.add(AuditEvent(actor_id=user.id, action="case.updated", resource="case",
                      resource_id=str(case.id), details=details))
    db.commit()
    return case_summary(case, txn)


@router.get("/cases/{case_id}/history")
def case_history(case_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[dict]:
    case = db.get(InvestigationCase, case_id)
    if case is None or (user.role != "Admin" and case.assignee_id != user.id):
        raise HTTPException(404, "Case not found.")
    return [event_summary(event, include_details=True) for event in db.scalars(
        select(AuditEvent).where(AuditEvent.resource == "case", AuditEvent.resource_id == str(case_id))
        .order_by(AuditEvent.id.desc()).limit(200)
    )]


def event_summary(event: AuditEvent, include_details: bool = False) -> dict:
    return {"id": event.id, "actor_id": event.actor_id, "action": event.action,
            "resource": event.resource, "resource_id": event.resource_id,
            "created_at": event.created_at, "details": event.details if include_details else {}}


@router.get("/audit")
def audit_events(
    action: str | None = Query(None, max_length=48),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> list[dict]:
    query = select(AuditEvent)
    if action:
        query = query.where(AuditEvent.action == action)
    return [event_summary(event) for event in db.scalars(
        query.order_by(AuditEvent.id.desc()).offset(offset).limit(limit)
    )]
