from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.metrics import set_db_reachability
from app.db.session import get_db_session

router = APIRouter(tags=["health"])


@router.get("/health/live", include_in_schema=False)
def liveness() -> dict[str, str]:
    """Liveness probe: verifies process is alive and accepting connections."""
    return {"status": "alive"}


@router.get("/health/ready", include_in_schema=False)
def readiness(db: Session = Depends(get_db_session)) -> dict[str, str]:
    """Readiness probe: safely verifies core dependencies without leaking internal topology."""
    try:
        db.execute(text("SELECT 1"))
        set_db_reachability(True)
    except Exception as exc:
        set_db_reachability(False)
        # Content-free error response: do not leak connection strings, hostnames, or credentials
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Core dependency unavailable",
        ) from exc

    return {
        "status": "ready",
        "service": "northstar-api",
        "version": "1.0.0",
        "database": "reachable",
    }
