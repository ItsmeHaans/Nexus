from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import subprocess, sys, webbrowser

from backend.database import get_db
from backend.models.app import App
from backend.schemas.app import AppCreate, AppUpdate, AppOut

router = APIRouter(prefix="/api/apps", tags=["apps"])


@router.get("", response_model=List[AppOut])
def get_apps(db: Session = Depends(get_db)):
    return db.query(App).order_by(App.sort_order.asc(), App.created_at.asc()).all()


@router.post("", response_model=AppOut, status_code=201)
def create_app(payload: AppCreate, db: Session = Depends(get_db)):
    app = App(**payload.model_dump())
    db.add(app); db.commit(); db.refresh(app)
    return app


@router.patch("/{app_id}", response_model=AppOut)
def update_app(app_id: int, payload: AppUpdate, db: Session = Depends(get_db)):
    app = db.query(App).filter(App.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="App not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(app, k, v)
    db.commit(); db.refresh(app)
    return app


@router.delete("/{app_id}", status_code=204)
def delete_app(app_id: int, db: Session = Depends(get_db)):
    app = db.query(App).filter(App.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="App not found")
    db.delete(app); db.commit()


@router.post("/{app_id}/launch")
def launch_app(app_id: int, db: Session = Depends(get_db)):
    app = db.query(App).filter(App.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="App not found")

    try:
        if app.app_type == 'web' and app.url:
            webbrowser.open(app.url)
        elif app.exec_path:
            if sys.platform == 'win32':
                subprocess.Popen([app.exec_path], shell=True)
            else:
                subprocess.Popen(['open', app.exec_path])
        else:
            raise HTTPException(status_code=400, detail="No launch target")
        return {"status": "launched"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))