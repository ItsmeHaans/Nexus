"""
wishlist.py — NikiPanel Wishlist Page
FastAPI routes for wishlist management with SQLite
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import sqlite3, os, base64, json
from datetime import datetime

router = APIRouter(prefix="/api/wishlist", tags=["wishlist"])

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "wishlist.db")

# ═══════════════════════════════════════════
# DB INIT
# ═══════════════════════════════════════════

def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS wishlist (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL,
                price       REAL,
                link        TEXT,
                link_type   TEXT    DEFAULT 'web',
                image_data  TEXT,
                priority    TEXT    DEFAULT 'Medium',
                status      TEXT    DEFAULT 'Belum',
                notes       TEXT,
                sort_order  INTEGER DEFAULT 0,
                created_at  TEXT    DEFAULT (datetime('now')),
                bought_at   TEXT
            )
        """)
        conn.commit()

init_db()

# ═══════════════════════════════════════════
# SCHEMAS
# ═══════════════════════════════════════════

class WishlistItem(BaseModel):
    name:       str
    price:      Optional[float] = None
    link:       Optional[str]   = None
    link_type:  Optional[str]   = "web"
    image_data: Optional[str]   = None
    priority:   Optional[str]   = "Medium"
    status:     Optional[str]   = "Belum"
    notes:      Optional[str]   = None
    sort_order: Optional[int]   = 0

class WishlistPatch(BaseModel):
    name:       Optional[str]   = None
    price:      Optional[float] = None
    link:       Optional[str]   = None
    link_type:  Optional[str]   = None
    image_data: Optional[str]   = None
    priority:   Optional[str]   = None
    status:     Optional[str]   = None
    notes:      Optional[str]   = None
    sort_order: Optional[int]   = None
    bought_at:  Optional[str]   = None

class ReorderItem(BaseModel):
    id:         int
    sort_order: int

class ReorderPayload(BaseModel):
    items: list[ReorderItem]

# ═══════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════

def row_to_dict(row):
    return dict(row)

# ═══════════════════════════════════════════
# ROUTES
# ═══════════════════════════════════════════

@router.get("/")
def get_items(
    sort:    str = "order",
    asc_dir: bool = True,
    search:  str = "",
    priority: str = "",
    status:   str = ""
):
    sort_map = {
        "order":    "sort_order",
        "priority": "CASE priority WHEN 'High' THEN 0 WHEN 'Medium' THEN 1 WHEN 'Low' THEN 2 END",
        "price":    "price",
        "name":     "name",
        "status":   "status",
    }
    order_col = sort_map.get(sort, "sort_order")
    direction = "ASC" if asc_dir else "DESC"

    query  = f"SELECT * FROM wishlist WHERE 1=1"
    params = []

    if search:
        query += " AND (name LIKE ? OR notes LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if priority:
        query += " AND priority = ?"
        params.append(priority)
    if status:
        query += " AND status = ?"
        params.append(status)

    query += f" ORDER BY {order_col} {direction}"

    with get_db() as conn:
        rows = conn.execute(query, params).fetchall()
    return [row_to_dict(r) for r in rows]


@router.post("/", status_code=201)
def create_item(item: WishlistItem):
    with get_db() as conn:
        cur = conn.execute("""
            INSERT INTO wishlist (name, price, link, link_type, image_data, priority, status, notes, sort_order)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (item.name, item.price, item.link, item.link_type,
              item.image_data, item.priority, item.status, item.notes, item.sort_order))
        conn.commit()
        row = conn.execute("SELECT * FROM wishlist WHERE id=?", (cur.lastrowid,)).fetchone()
    return row_to_dict(row)


@router.patch("/{item_id}")
def patch_item(item_id: int, data: WishlistPatch):
    fields = {k: v for k, v in data.model_dump(exclude_none=True).items()}
    if not fields:
        raise HTTPException(400, "No fields to update")

    # If status set to Done and no bought_at, set it now
    if fields.get("status") == "Done" and "bought_at" not in fields:
        fields["bought_at"] = datetime.now().isoformat()

    set_clause = ", ".join(f"{k}=?" for k in fields)
    vals       = list(fields.values()) + [item_id]

    with get_db() as conn:
        conn.execute(f"UPDATE wishlist SET {set_clause} WHERE id=?", vals)
        conn.commit()
        row = conn.execute("SELECT * FROM wishlist WHERE id=?", (item_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Item not found")
    return row_to_dict(row)


@router.delete("/{item_id}", status_code=204)
def delete_item(item_id: int):
    with get_db() as conn:
        conn.execute("DELETE FROM wishlist WHERE id=?", (item_id,))
        conn.commit()


@router.post("/reorder")
def reorder_items(payload: ReorderPayload):
    with get_db() as conn:
        for item in payload.items:
            conn.execute("UPDATE wishlist SET sort_order=? WHERE id=?",
                         (item.sort_order, item.id))
        conn.commit()
    return {"ok": True}