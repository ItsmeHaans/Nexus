from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import subprocess, sys

from backend.database import get_db
from backend.models.game import Game
from backend.schemas.game import GameCreate, GameUpdate, GameOut

router = APIRouter(prefix="/api/games", tags=["games"])


@router.get("", response_model=List[GameOut])
def get_games(db: Session = Depends(get_db)):
    return db.query(Game).order_by(Game.sort_order.asc(), Game.created_at.asc()).all()


@router.post("", response_model=GameOut, status_code=201)
def create_game(payload: GameCreate, db: Session = Depends(get_db)):
    game = Game(**payload.model_dump())
    db.add(game)
    db.commit()
    db.refresh(game)
    return game


@router.patch("/{game_id}", response_model=GameOut)
def update_game(game_id: int, payload: GameUpdate, db: Session = Depends(get_db)):
    game = db.query(Game).filter(Game.id == game_id).first()
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(game, k, v)
    db.commit()
    db.refresh(game)
    return game


@router.delete("/{game_id}", status_code=204)
def delete_game(game_id: int, db: Session = Depends(get_db)):
    game = db.query(Game).filter(Game.id == game_id).first()
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    db.delete(game)
    db.commit()


@router.post("/{game_id}/launch")
def launch_game(game_id: int, db: Session = Depends(get_db)):
    game = db.query(Game).filter(Game.id == game_id).first()
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    if not game.launch_path:
        raise HTTPException(status_code=400, detail="No launch path configured")
    try:
        if sys.platform == 'win32':
            subprocess.Popen([game.launch_path], shell=True)
        else:
            subprocess.Popen(['open', game.launch_path])
        return {"status": "launched"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))