
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.dependencies import get_db
from app.models.investigation import Investigation
from app.models.user import User
from app.schemas.investigation import (
    InvestigationCreate,
    InvestigationResponse,
    InvestigationUpdate,
)

router = APIRouter(
    prefix="/investigations",
    tags=["Investigations"],
)


@router.post(
    "/",
    response_model=InvestigationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_investigation(
    investigation_data: InvestigationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    new_investigation = Investigation(
        title=investigation_data.title,
        description=investigation_data.description,
        created_by=current_user.id,
    )

    db.add(new_investigation)
    db.commit()
    db.refresh(new_investigation)

    return new_investigation


@router.get(
    "/",
    response_model=list[InvestigationResponse],
)
def get_investigations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Investigation)
        .filter(Investigation.created_by == current_user.id)
        .all()
    )

@router.get(
    "/{investigation_id}",
    response_model=InvestigationResponse,
)
def get_investigation(
    investigation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    investigation = (
        db.query(Investigation)
        .filter(
            Investigation.id == investigation_id,
            Investigation.created_by == current_user.id,
        )
        .first()
    )

    if investigation is None:
        raise HTTPException(
            status_code=404,
            detail="İnceleme kaydı bulunamadı.",
        )

    return investigation

@router.patch(
    "/{investigation_id}",
    response_model=InvestigationResponse,
)
def update_investigation(
    investigation_id: int,
    update_data: InvestigationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    investigation = (
        db.query(Investigation)
        .filter(
            Investigation.id == investigation_id,
            Investigation.created_by == current_user.id,
        )
        .first()
    )

    if investigation is None:
        raise HTTPException(
            status_code=404,
            detail="İnceleme kaydı bulunamadı.",
        )

    investigation.status = update_data.status

    db.commit()
    db.refresh(investigation)

    return investigation
