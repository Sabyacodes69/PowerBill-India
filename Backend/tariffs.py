
"""
PowerBill India
File: backend/routers/tariffs.py

Purpose:
    - Retrieve verified electricity tariffs.
    - Filter tariffs by state, DISCOM and consumer category.
    - Filter by supply type and billing cycle.
    - Retrieve tariff details and progressive slabs.
    - Check tariff validity for a selected billing date.

Security:
    Public endpoints expose only approved, verified tariffs.
    Tariff creation, editing and approval must be restricted
    to authenticated administrators in a separate admin router.
"""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from database import get_db
from models import (
    Tariff,
    TariffSlab,
    State,
    Discom,
    ConsumerCategory,
)
from schemas import TariffResponse


# ============================================
# ROUTER CONFIGURATION
# ============================================

router = APIRouter(
    prefix="/api/tariffs",
    tags=["Electricity Tariffs"]
)


# ============================================
# PUBLIC TARIFF FILTER
# ============================================

def get_public_tariff_query(
    db: Session,
    billing_date: date
):
    """
    Return only active, approved and verified tariffs
    that are effective on the requested date.
    """

    return (
        db.query(Tariff)
        .options(
            joinedload(Tariff.slabs),
            joinedload(Tariff.state),
            joinedload(Tariff.discom),
            joinedload(Tariff.category),
        )
        .filter(
            Tariff.active == True,
            Tariff.approval_status == "APPROVED",
            Tariff.verification_status == "VERIFIED",
            Tariff.effective_from <= billing_date,
        )
        .filter(
            (Tariff.effective_to.is_(None))
            | (Tariff.effective_to >= billing_date)
        )
    )


# ============================================
# GET ALL VERIFIED TARIFFS
# ============================================

@router.get(
    "/",
    response_model=list[TariffResponse],
    summary="Get verified electricity tariffs"
)
def get_all_tariffs(
    state_code: Optional[str] = Query(
        default=None,
        description="State code, for example OD"
    ),
    discom_code: Optional[str] = Query(
        default=None,
        description="DISCOM code, for example TPCODL"
    ),
    category_code: Optional[str] = Query(
        default=None,
        description="Consumer category code"
    ),
    supply_type: Optional[str] = Query(
        default=None,
        description="LT, HT or EHT"
    ),
    billing_cycle: Optional[str] = Query(
        default=None,
        description="monthly or bimonthly"
    ),
    billing_date: date = Query(
        default_factory=date.today,
        description="Date for which the tariff must be effective"
    ),
    db: Session = Depends(get_db)
):
    """
    Retrieve verified tariffs using optional filters.

    Examples:
        GET /api/tariffs/
        GET /api/tariffs/?state_code=OD
        GET /api/tariffs/?discom_code=TPCODL
        GET /api/tariffs/?category_code=DOMESTIC
        GET /api/tariffs/?supply_type=LT
        GET /api/tariffs/?billing_cycle=monthly
    """

    query = get_public_tariff_query(db, billing_date)

    # Filter by state
    if state_code:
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

        query = query.filter(
            Tariff.state_id == state.id
        )

    # Filter by DISCOM
    if discom_code:
        discom = (
            db.query(Discom)
            .filter(
                Discom.code == discom_code.strip().upper(),
                Discom.active == True
            )
            .first()
        )

        if not discom:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="DISCOM not found."
            )

        query = query.filter(
            Tariff.discom_id == discom.id
        )

    # Filter by consumer category
    if category_code:
        category = (
            db.query(ConsumerCategory)
            .filter(
                ConsumerCategory.code == category_code.strip().upper(),
                ConsumerCategory.active == True
            )
            .first()
        )

        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Consumer category not found."
            )

        query = query.filter(
            Tariff.category_id == category.id
        )

    # Filter by supply type
    if supply_type:
        selected_supply = supply_type.strip().upper()

        if selected_supply not in {"LT", "HT", "EHT"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Supply type must be LT, HT or EHT."
            )

        query = query.filter(
            Tariff.supply_type == selected_supply
        )

    # Filter by billing cycle
    if billing_cycle:
        selected_cycle = billing_cycle.strip().lower()

        if selected_cycle not in {"monthly", "bimonthly"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Billing cycle must be monthly or bimonthly."
            )

        query = query.filter(
            Tariff.billing_cycle == selected_cycle
        )

    return query.order_by(
        Tariff.effective_from.desc(),
        Tariff.tariff_name.asc()
    ).all()


# ============================================
# GET TARIFFS BY STATE
# ============================================

@router.get(
    "/state/{state_code}",
    response_model=list[TariffResponse],
    summary="Get tariffs for a state"
)
def get_tariffs_by_state(
    state_code: str,
    billing_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db)
):
    """
    Retrieve effective verified tariffs for a state.

    Example:
        GET /api/tariffs/state/OD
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
        get_public_tariff_query(db, billing_date)
        .filter(Tariff.state_id == state.id)
        .order_by(Tariff.tariff_name.asc())
        .all()
    )


# ============================================
# GET TARIFFS BY DISCOM
# ============================================

@router.get(
    "/discom/{discom_code}",
    response_model=list[TariffResponse],
    summary="Get tariffs for a DISCOM"
)
def get_tariffs_by_discom(
    discom_code: str,
    billing_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db)
):
    """
    Retrieve verified tariffs for a particular DISCOM.

    Example:
        GET /api/tariffs/discom/TPCODL
    """

    discom = (
        db.query(Discom)
        .filter(
            Discom.code == discom_code.strip().upper(),
            Discom.active == True
        )
        .first()
    )

    if not discom:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="DISCOM not found."
        )

    return (
        get_public_tariff_query(db, billing_date)
        .filter(Tariff.discom_id == discom.id)
        .order_by(Tariff.tariff_name.asc())
        .all()
    )


# ============================================
# GET TARIFFS BY CONSUMER CATEGORY
# ============================================

@router.get(
    "/category/{category_code}",
    response_model=list[TariffResponse],
    summary="Get tariffs by consumer category"
)
def get_tariffs_by_category(
    category_code: str,
    billing_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db)
):
    """
    Retrieve verified tariffs for a consumer category.

    Example:
        GET /api/tariffs/category/DOMESTIC
    """

    category = (
        db.query(ConsumerCategory)
        .filter(
            ConsumerCategory.code == category_code.strip().upper(),
            ConsumerCategory.active == True
        )
        .first()
    )

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Consumer category not found."
        )

    return (
        get_public_tariff_query(db, billing_date)
        .filter(Tariff.category_id == category.id)
        .order_by(Tariff.tariff_name.asc())
        .all()
    )


# ============================================
# GET TARIFF BY ID
# ============================================

@router.get(
    "/id/{tariff_id}",
    response_model=TariffResponse,
    summary="Get individual tariff details"
)
def get_tariff_by_id(
    tariff_id: int,
    billing_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db)
):
    """
    Retrieve a single verified tariff by its database ID.
    """

    tariff = (
        get_public_tariff_query(db, billing_date)
        .filter(Tariff.id == tariff_id)
        .first()
    )

    if not tariff:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No approved and verified effective tariff found."
        )

    return tariff


# ============================================
# GET TARIFF SLABS
# ============================================

@router.get(
    "/id/{tariff_id}/slabs",
    summary="Get tariff consumption slabs"
)
def get_tariff_slabs(
    tariff_id: int,
    billing_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db)
):
    """
    Retrieve progressive tariff slabs for a verified tariff.
    """

    tariff = (
        get_public_tariff_query(db, billing_date)
        .filter(Tariff.id == tariff_id)
        .first()
    )

    if not tariff:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Verified tariff not found."
        )

    slabs = sorted(
        tariff.slabs,
        key=lambda slab: slab.minimum_units
    )

    return {
        "success": True,
        "tariff_id": tariff.id,
        "tariff_name": tariff.tariff_name,
        "supply_type": tariff.supply_type,
        "slab_count": len(slabs),
        "slabs": [
            {
                "id": slab.id,
                "minimum_units": slab.minimum_units,
                "maximum_units": slab.maximum_units,
                "rate_per_unit": slab.rate_per_unit,
                "slab_label": slab.slab_label
            }
            for slab in slabs
        ]
    }


# ============================================
# CHECK TARIFF AVAILABILITY
# ============================================

@router.get(
    "/availability/check",
    summary="Check whether a tariff is available"
)
def check_tariff_availability(
    state_code: str,
    discom_code: str,
    category_code: str,
    supply_type: str = "LT",
    billing_cycle: str = "monthly",
    billing_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db)
):
    """
    Check whether a verified tariff exists for a specific
    combination of state, DISCOM, category and connection.

    This endpoint does not invent or estimate missing rates.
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
            detail="State not found."
        )

    discom = (
        db.query(Discom)
        .filter(
            Discom.code == discom_code.strip().upper(),
            Discom.state_id == state.id,
            Discom.active == True
        )
        .first()
    )

    if not discom:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="DISCOM not found in the selected state."
        )

    category = (
        db.query(ConsumerCategory)
        .filter(
            ConsumerCategory.code == category_code.strip().upper(),
            ConsumerCategory.active == True
        )
        .first()
    )

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Consumer category not found."
        )

    selected_supply = supply_type.strip().upper()
    selected_cycle = billing_cycle.strip().lower()

    if selected_supply not in {"LT", "HT", "EHT"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid supply type."
        )

    if selected_cycle not in {"monthly", "bimonthly"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid billing cycle."
        )

    tariff = (
        get_public_tariff_query(db, billing_date)
        .filter(
            Tariff.state_id == state.id,
            Tariff.discom_id == discom.id,
            Tariff.category_id == category.id,
            Tariff.supply_type == selected_supply,
            Tariff.billing_cycle == selected_cycle
        )
        .order_by(Tariff.effective_from.desc())
        .first()
    )

    if not tariff:
        return {
            "success": True,
            "available": False,
            "message": (
                "No approved and verified tariff is available "
                "for the selected connection."
            ),
            "calculation_enabled": False
        }

    return {
        "success": True,
        "available": True,
        "calculation_enabled": True,
        "tariff_id": tariff.id,
        "tariff_name": tariff.tariff_name,
        "state": state.name,
        "discom": discom.name,
        "category": category.name,
        "supply_type": tariff.supply_type,
        "billing_cycle": tariff.billing_cycle,
        "effective_from": tariff.effective_from,
        "effective_to": tariff.effective_to,
        "verification_status": tariff.verification_status,
        "approval_status": tariff.approval_status
    }
