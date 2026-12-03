
"""
PowerBill India
File: backend/routers/states.py

Purpose:
    - Retrieve all Indian states and Union Territories.
    - Filter states and UTs.
    - Retrieve an individual state using its code.
    - Support active/inactive state filtering.

Authentication:
    Read-only public endpoints.
    State creation and modification should be restricted
    to authenticated administrators.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from database import get_db
from models import State
from schemas import StateResponse


# ============================================
# ROUTER CONFIGURATION
# ============================================

router = APIRouter(
    prefix="/api/states",
    tags=["States & Union Territories"]
)


# ============================================
# GET ALL STATES AND UNION TERRITORIES
# ============================================

@router.get(
    "/",
    response_model=list[StateResponse],
    summary="Get all Indian states and UTs"
)
def get_all_states(
    region_type: Optional[str] = Query(
        default=None,
        description="Filter by STATE or UT"
    ),
    active_only: bool = Query(
        default=True,
        description="Return only active states and UTs"
    ),
    db: Session = Depends(get_db)
):
    """
    Returns all configured Indian states and Union Territories.

    Example:
        GET /api/states/
        GET /api/states/?region_type=STATE
        GET /api/states/?region_type=UT
        GET /api/states/?active_only=false
    """

    query = db.query(State)

    if active_only:
        query = query.filter(State.is_active == True)

    if region_type:
        region_type = region_type.strip().upper()

        if region_type not in ["STATE", "UT"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid region_type. Use STATE or UT."
            )

        query = query.filter(
            State.region_type == region_type
        )

    states = query.order_by(State.name.asc()).all()

    return states


# ============================================
# GET STATE BY CODE
# ============================================

@router.get(
    "/{state_code}",
    response_model=StateResponse,
    summary="Get state or UT by code"
)
def get_state_by_code(
    state_code: str,
    db: Session = Depends(get_db)
):
    """
    Retrieve one state or Union Territory using its unique code.

    Example:
        GET /api/states/OD
        GET /api/states/DL
    """

    code = state_code.strip().upper()

    state = (
        db.query(State)
        .filter(State.code == code)
        .first()
    )

    if not state or not state.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="State or Union Territory not found."
        )

    return state


# ============================================
# GET STATES ONLY
# ============================================

@router.get(
    "/type/states",
    response_model=list[StateResponse],
    summary="Get Indian states only"
)
def get_states_only(
    db: Session = Depends(get_db)
):
    """
    Returns active Indian states, excluding Union Territories.
    """

    return (
        db.query(State)
        .filter(
            State.region_type == "STATE",
            State.is_active == True
        )
        .order_by(State.name.asc())
        .all()
    )


# ============================================
# GET UNION TERRITORIES ONLY
# ============================================

@router.get(
    "/type/union-territories",
    response_model=list[StateResponse],
    summary="Get Indian Union Territories"
)
def get_union_territories(
    db: Session = Depends(get_db)
):
    """
    Returns active Union Territories only.
    """

    return (
        db.query(State)
        .filter(
            State.region_type == "UT",
            State.is_active == True
        )
        .order_by(State.name.asc())
        .all()
    )


# ============================================
# GET STATE COUNT
# ============================================

@router.get(
    "/statistics/count",
    summary="Get state and UT count"
)
def get_state_statistics(
    db: Session = Depends(get_db)
):
    """
    Returns the number of configured active states and UTs.
    """

    total_states = (
        db.query(State)
        .filter(
            State.region_type == "STATE",
            State.is_active == True
        )
        .count()
    )

    total_uts = (
        db.query(State)
        .filter(
            State.region_type == "UT",
            State.is_active == True
        )
        .count()
    )

    return {
        "success": True,
        "total_states": total_states,
        "total_union_territories": total_uts,
        "total_regions": total_states + total_uts
    }
