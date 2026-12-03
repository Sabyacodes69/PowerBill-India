
"""
PowerBill India
File: backend/routers/discoms.py

Purpose:
    - Retrieve all electricity distribution companies.
    - Filter DISCOMs by state.
    - Retrieve individual DISCOM details.
    - Filter by integration status.
    - Provide DISCOM statistics.

Important:
    Public endpoints are read-only.
    DISCOM creation, updating and deletion must be
    restricted to authenticated administrators.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from database import get_db
from models import Discom, State
from schemas import DiscomResponse


# ============================================
# ROUTER CONFIGURATION
# ============================================

router = APIRouter(
    prefix="/api/discoms",
    tags=["Electricity Distribution Companies"]
)


# ============================================
# GET ALL DISCOMS
# ============================================

@router.get(
    "/",
    response_model=list[DiscomResponse],
    summary="Get all electricity distribution companies"
)
def get_all_discoms(
    state_code: Optional[str] = Query(
        default=None,
        description="Filter DISCOMs using state code, e.g. OD"
    ),
    integration_status: Optional[str] = Query(
        default=None,
        description="Filter by integration status"
    ),
    active_only: bool = Query(
        default=True,
        description="Return only active DISCOMs"
    ),
    db: Session = Depends(get_db)
):
    """
    Retrieve configured DISCOMs.

    Examples:
        GET /api/discoms/
        GET /api/discoms/?state_code=OD
        GET /api/discoms/?active_only=false
        GET /api/discoms/?integration_status=ACTIVE
    """

    query = (
        db.query(Discom)
        .options(joinedload(Discom.state))
    )

    if active_only:
        query = query.filter(Discom.active == True)

    if state_code:
        state = (
            db.query(State)
            .filter(State.code == state_code.strip().upper())
            .first()
        )

        if not state:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="State or Union Territory not found."
            )

        query = query.filter(
            Discom.state_id == state.id
        )

    if integration_status:
        allowed_statuses = {
            "NOT_CONFIGURED",
            "TESTING",
            "ACTIVE",
            "SUSPENDED"
        }

        selected_status = integration_status.strip().upper()

        if selected_status not in allowed_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "Invalid integration status.",
                    "allowed_values": sorted(allowed_statuses)
                }
            )

        query = query.filter(
            Discom.integration_status == selected_status
        )

    return query.order_by(Discom.name.asc()).all()


# ============================================
# GET DISCOMS BY STATE
# ============================================

@router.get(
    "/state/{state_code}",
    response_model=list[DiscomResponse],
    summary="Get DISCOMs for a particular state"
)
def get_discoms_by_state(
    state_code: str,
    db: Session = Depends(get_db)
):
    """
    Retrieve all active DISCOMs belonging to a state or UT.

    Example:
        GET /api/discoms/state/OD
    """

    state = (
        db.query(State)
        .filter(
            State.code == state_code.strip().upper(),
            State.active == True
        )
        .first()
    )

    if not state:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="State or Union Territory not found."
        )

    return (
        db.query(Discom)
        .filter(
            Discom.state_id == state.id,
            Discom.active == True
        )
        .order_by(Discom.name.asc())
        .all()
    )


# ============================================
# GET SINGLE DISCOM
# ============================================

@router.get(
    "/{discom_code}",
    response_model=DiscomResponse,
    summary="Get DISCOM details by code"
)
def get_discom_by_code(
    discom_code: str,
    db: Session = Depends(get_db)
):
    """
    Retrieve a DISCOM using its unique code.

    Example:
        GET /api/discoms/TPCODL
    """

    discom = (
        db.query(Discom)
        .options(joinedload(Discom.state))
        .filter(
            Discom.code == discom_code.strip().upper(),
            Discom.active == True
        )
        .first()
    )

    if not discom:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Electricity distribution company not found."
        )

    return discom


# ============================================
# GET DISCOM STATISTICS
# ============================================

@router.get(
    "/statistics/summary",
    summary="Get DISCOM statistics"
)
def get_discom_statistics(
    db: Session = Depends(get_db)
):
    """
    Return DISCOM counts and integration status.
    """

    total_discoms = (
        db.query(Discom)
        .filter(Discom.active == True)
        .count()
    )

    configured = (
        db.query(Discom)
        .filter(
            Discom.active == True,
            Discom.integration_status == "ACTIVE"
        )
        .count()
    )

    testing = (
        db.query(Discom)
        .filter(
            Discom.active == True,
            Discom.integration_status == "TESTING"
        )
        .count()
    )

    not_configured = (
        db.query(Discom)
        .filter(
            Discom.active == True,
            Discom.integration_status == "NOT_CONFIGURED"
        )
        .count()
    )

    suspended = (
        db.query(Discom)
        .filter(
            Discom.active == True,
            Discom.integration_status == "SUSPENDED"
        )
        .count()
    )

    return {
        "success": True,
        "total_discoms": total_discoms,
        "active_integrations": configured,
        "testing_integrations": testing,
        "not_configured": not_configured,
        "suspended_integrations": suspended
    }
