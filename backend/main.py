# backend/main.py

import uvicorn
import socket
import sys
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

# ── Cari port yang tersedia ───────────────────────────────────
# Dimulai dari PORT_START, naik sampai ketemu yang kosong
PORT_START = 8765
PORT_RANGE = 10       # coba 8765, 8766, ..., 8774

def find_free_port(start: int, count: int) -> int:
    for port in range(start, start + count):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            # SO_REUSEADDR: hindari "port already in use" false positive
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", port))
                return port   # Port ini kosong, pakai ini
            except OSError:
                continue      # Port ini terpakai, coba berikutnya
    raise RuntimeError(f"Tidak ada port kosong di range {start}-{start+count-1}")

PORT = find_free_port(PORT_START, PORT_RANGE)

# ── Tulis port yang dipakai ke file ──────────────────────────
# Electron akan baca file ini untuk tahu port berapa yang aktif
# Sehingga frontend otomatis fetch ke port yang benar
PORT_FILE = os.path.join(os.path.dirname(__file__), "..", ".port")

with open(PORT_FILE, "w") as f:
    f.write(str(PORT))

print(f"[NikiPanel] Backend berjalan di port {PORT}", flush=True)

# ── Import DB & models ────────────────────────────────────────
from backend.database import engine, Base
import backend.models  # noqa: F401

from backend.routes import clients, tasks, routines, notes, invest, apps, academics, codes, wishlist, games

Base.metadata.create_all(bind=engine)

# ── FastAPI app ───────────────────────────────────────────────
app = FastAPI(
    title="NikiPanel API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(clients.router)
app.include_router(tasks.router)
app.include_router(routines.router)
app.include_router(notes.router)
app.include_router(invest.router)
app.include_router(apps.router)
app.include_router(academics.router)
app.include_router(codes.router)
app.include_router(wishlist.router)
app.include_router(games.router)

@app.get("/api/health")
def health():
    return {"status": "ok", "port": PORT}

if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host="127.0.0.1",
        port=PORT,
        reload=False,
        log_level="info"
    )