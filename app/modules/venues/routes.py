from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.venues import schemas, service
from app.modules.users import models as user_models
from app.modules.users.deps import require_manager_or_admin, require_admin

router = APIRouter()


@router.post("/", response_model=schemas.VenueOut)
@router.post("", response_model=schemas.VenueOut, include_in_schema=False)
def create_venue(
    venue_in: schemas.VenueCreate,
    db: Session = Depends(get_db),
    _: user_models.User = Depends(require_manager_or_admin),
):
    return service.create_venue(db, venue_in)


@router.get("/", response_model=schemas.VenueList)
@router.get("", response_model=schemas.VenueList, include_in_schema=False)
def list_venues(
    q: Optional[str] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    items, total = service.list_venues(db, q=q, skip=skip, limit=limit)
    return {"items": items, "total": total}


@router.get("/{venue_id}", response_model=schemas.VenueOut)
def get_venue(
    venue_id: int,
    db: Session = Depends(get_db),
):
    venue = service.get_venue(db, venue_id)
    if not venue:
        raise HTTPException(status_code=404, detail="Venue not found")
    return venue


@router.put("/{venue_id}", response_model=schemas.VenueOut)
def update_venue(
    venue_id: int,
    venue_in: schemas.VenueUpdate,
    db: Session = Depends(get_db),
    _: user_models.User = Depends(require_admin),
):
    venue = service.get_venue(db, venue_id)
    if not venue:
        raise HTTPException(status_code=404, detail="Venue not found")
    return service.update_venue(db, venue, venue_in)


@router.delete("/{venue_id}", status_code=204)
def delete_venue(
    venue_id: int,
    db: Session = Depends(get_db),
    _: user_models.User = Depends(require_admin),
):
    venue = service.get_venue(db, venue_id)
    if not venue:
        raise HTTPException(status_code=404, detail="Venue not found")
    service.delete_venue(db, venue)
    return
