from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import asc
from backend.database import get_db
from backend.models.client import Client, StatusEnum, ProgressEnum
from backend.schemas.client import ClientCreate, ClientUpdate, ClientOut, ReorderRequest
from typing import Optional

router = APIRouter(prefix="/api/clients", tags=["clients"])

# ── Status cycle order (for frontend reference) ──────────────────────────────
STATUS_ORDER = [
    StatusEnum.contacted,
    StatusEnum.allowed,
    StatusEnum.sent,
    StatusEnum.reviewed,
    StatusEnum.negotiation,
    StatusEnum.accepted,
    StatusEnum.rejected,
]

# ── Leads priority (for sort=leads) ──────────────────────────────────────────
LEADS_PRIORITY = {
    StatusEnum.negotiation: 0,
    StatusEnum.reviewed:    1,
    StatusEnum.accepted:    2,
    StatusEnum.sent:        3,
    StatusEnum.allowed:     4,
    StatusEnum.contacted:   5,
    StatusEnum.rejected:    6,
}

PROGRESS_PRIORITY = {
    "No Progress": 0,
    "In Progress": 1,
    "Web Done":    2,
    "Demo Done":   3,
    "Sent":        4,
}

@router.get("/", response_model=list[ClientOut])
def list_clients(
    sort: Optional[str] = "order",     # order | leads | deadline | progress
    asc_dir: Optional[bool] = True,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    q = db.query(Client)

    if search:
        q = q.filter(Client.name.ilike(f"%{search}%"))

    clients = q.all()

    # Sorting
    if sort == "leads":
        clients.sort(key=lambda c: (LEADS_PRIORITY.get(c.status, 99), c.sort_order))
    elif sort == "deadline":
        clients.sort(key=lambda c: (c.deadline is None, c.deadline), reverse=not asc_dir)
    elif sort == "progress":
        clients.sort(key=lambda c: PROGRESS_PRIORITY.get(c.progress.value, 0), reverse=not asc_dir)
    else:  # order
        clients.sort(key=lambda c: c.sort_order)
        if not asc_dir:
            clients.reverse()

    return clients


@router.post("/", response_model=ClientOut, status_code=201)
def create_client(payload: ClientCreate, db: Session = Depends(get_db)):
    # Assign sort_order = max + 1
    max_order = db.query(Client).count()
    client = Client(**payload.model_dump(), sort_order=max_order)
    db.add(client)
    db.commit()
    db.refresh(client)
    return client


@router.patch("/{client_id}", response_model=ClientOut)
def update_client(client_id: int, payload: ClientUpdate, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(404, "Client not found")
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(client, field, val)
    db.commit()
    db.refresh(client)
    return client


@router.delete("/{client_id}", status_code=204)
def delete_client(client_id: int, db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(404, "Client not found")
    db.delete(client)
    db.commit()


@router.post("/reorder", status_code=200)
def reorder_clients(payload: ReorderRequest, db: Session = Depends(get_db)):
    """Bulk update sort_order after drag-drop. Only updates order, doesn't affect sort/filter."""
    for item in payload.items:
        db.query(Client).filter(Client.id == item.id).update({"sort_order": item.sort_order})
    db.commit()
    return {"ok": True}


@router.patch("/{client_id}/cycle-status", response_model=ClientOut)
def cycle_status(client_id: int, db: Session = Depends(get_db)):
    """Cycle to next status in order."""
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(404, "Client not found")
    cur_idx = STATUS_ORDER.index(client.status) if client.status in STATUS_ORDER else 0
    client.status = STATUS_ORDER[(cur_idx + 1) % len(STATUS_ORDER)]
    db.commit()
    db.refresh(client)
    return client