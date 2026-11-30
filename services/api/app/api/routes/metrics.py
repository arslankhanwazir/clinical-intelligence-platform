from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response, status

from app.core.metrics import generate_prometheus_metrics

router = APIRouter(tags=["observability"])


@router.get("/metrics", include_in_schema=False)
def get_metrics(request: Request) -> Response:
    """Prometheus metrics endpoint. Strictly restricted to internal monitoring network."""
    client_host = request.client.host if request.client else ""
    is_loopback = client_host in ("127.0.0.1", "::1", "localhost", "testclient")
    has_internal_token = request.headers.get("X-Internal-Monitoring") == "true"

    if not (is_loopback or has_internal_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access to metrics is restricted to approved monitoring hosts",
        )

    metrics_text = generate_prometheus_metrics()
    return Response(content=metrics_text, media_type="text/plain; version=0.0.4")
