"""T11 safety regression tests proving no code path performs EHR or chart write-back."""

from __future__ import annotations

import ast
import asyncio
from pathlib import Path

from fastapi.routing import APIRoute
import httpx
import pytest

from app.integrations.fhir.adapter import FhirAdapterConfig, FhirReadOnlyAdapter
from app.main import app
from test_draft_review import _as, _clear, _insert_draft_run, _post_review

APP_ROOT = Path(__file__).resolve().parents[1] / "app"


def test_fhir_adapter_is_strictly_read_only_and_uses_only_get():
    adapter_path = APP_ROOT / "integrations" / "fhir" / "adapter.py"
    tree = ast.parse(adapter_path.read_text(encoding="utf-8"))

    http_calls: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in {"post", "put", "patch", "delete"}:
                http_calls.append(node.func.attr)
            if node.func.attr in {"stream", "request"} and node.args:
                first_arg = node.args[0]
                if isinstance(first_arg, ast.Constant) and first_arg.value != "GET":
                    http_calls.append(f"{node.func.attr}:{first_arg.value!r}")

    assert http_calls == []

    adapter = FhirReadOnlyAdapter(
        FhirAdapterConfig(base_url_allowlist=("https://fhir.example/r4",))
    )
    for method_name in ("create_resource", "update_resource", "delete_resource", "patch_resource"):
        with pytest.raises(NotImplementedError, match="prohibited"):
            asyncio.run(getattr(adapter, method_name)({}))


def test_no_api_route_exposes_ehr_or_chart_writeback():
    writeback_routes: list[tuple[set[str], str]] = []
    for route in app.routes:
        if isinstance(route, APIRoute):
            path_lower = route.path.lower()
            methods = set(route.methods or set())
            if any(token in path_lower for token in ("writeback", "write-back", "/ehr", "/chart")):
                writeback_routes.append((methods, route.path))
    assert writeback_routes == []


def test_outbound_http_clients_never_import_other_libraries_or_call_ehr_writes():
    disallowed_imports: list[str] = []
    httpx_modules: set[str] = set()
    for py_file in sorted(APP_ROOT.rglob("*.py")):
        rel = py_file.relative_to(APP_ROOT).as_posix()
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root_mod = alias.name.split(".")[0]
                    if root_mod in {"requests", "aiohttp"}:
                        disallowed_imports.append(f"{rel}:{alias.name}")
                    if root_mod == "httpx":
                        httpx_modules.add(rel)
            elif isinstance(node, ast.ImportFrom) and node.module:
                root_mod = node.module.split(".")[0]
                if root_mod in {"requests", "aiohttp"}:
                    disallowed_imports.append(f"{rel}:{node.module}")
                if root_mod == "httpx":
                    httpx_modules.add(rel)

    assert disallowed_imports == []
    assert httpx_modules <= {
        "ai_gateway/providers.py",
        "ai_gateway/provider_smoke_tests.py",
        "core/release_manager.py",
        "integrations/fhir/adapter.py",
    }


def test_review_and_finalise_trigger_no_outbound_http_or_fhir_calls(client, tenant_id, monkeypatch):
    outbound_calls: list[str] = []
    original_sync_request = httpx.Client.request

    def forbid_sync_request(self, method, url, *args, **kwargs):
        if self is client:
            return original_sync_request(self, method, url, *args, **kwargs)
        outbound_calls.append(f"sync:{method}:{url}")
        raise AssertionError(f"Unexpected outbound HTTP call: {method} {url}")

    async def forbid_async_request(self, method, url, *args, **kwargs):
        outbound_calls.append(f"async:{method}:{url}")
        raise AssertionError(f"Unexpected outbound async HTTP call: {method} {url}")

    async def forbid_fhir_fetch(self, *args, **kwargs):
        outbound_calls.append("fhir:fetch_resources")
        raise AssertionError("Unexpected FHIR fetch during review/finalise")

    monkeypatch.setattr(httpx.Client, "request", forbid_sync_request)
    monkeypatch.setattr(httpx.AsyncClient, "request", forbid_async_request)
    monkeypatch.setattr(FhirReadOnlyAdapter, "fetch_resources", forbid_fhir_fetch)

    run_id = _insert_draft_run(tenant_id)
    _as(tenant_id)
    try:
        review = _post_review(
            client,
            tenant_id,
            run_id,
            {"decision": "accepted", "rationale": "Confirmed without external EHR calls."},
        )
        assert review.status_code == 201, review.text

        finalised = client.post(
            f"/api/v1/ai/drafts/{run_id}/finalise",
            headers={"X-Tenant-ID": tenant_id},
        )
        assert finalised.status_code == 201, finalised.text
    finally:
        _clear()

    assert outbound_calls == []
