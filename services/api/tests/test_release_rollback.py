"""Unit tests for production release deployment and rollback manager."""

from __future__ import annotations

import json
import os
from pathlib import Path
import time
import pytest

from app.core.release_manager import (
    ChecksumMismatchError,
    HealthCheckFailedError,
    PreMigrationBackupMissingError,
    calculate_sha256,
    deploy_release,
    switch_current_symlink,
    validate_release_manifest,
    verify_pre_migration_backup,
)


class DummyHttpResponse:
    def __init__(self, status: int):
        self.status = status
        self.status_code = status


def _write_recent_backup_status(backup_repo: Path, age_seconds: int = 300) -> None:
    backup_repo.mkdir(parents=True, exist_ok=True)
    status_file = backup_repo.parent / "last_backup_status.json"
    status_file.write_text(
        json.dumps(
            {
                "status": "success",
                "stanza": "northstar",
                "type": "full",
                "completed_at": time.time() - age_seconds,
            }
        ),
        encoding="utf-8",
    )


def test_validate_release_manifest_success_and_tamper(tmp_path: Path):
    release_dir = tmp_path / "release-1.0.0"
    release_dir.mkdir()

    app_file = release_dir / "app.py"
    app_file.write_text("print('hello')", encoding="utf-8")
    app_hash = calculate_sha256(app_file)

    manifest_data = {
        "version": "1.0.0",
        "checksums": {
            "app.py": app_hash,
        },
    }
    manifest_file = release_dir / "manifest.json"
    manifest_file.write_text(json.dumps(manifest_data), encoding="utf-8")

    # Valid manifest
    validated = validate_release_manifest(release_dir)
    assert validated["version"] == "1.0.0"

    # Tamper with file
    app_file.write_text("print('tampered')", encoding="utf-8")
    with pytest.raises(ChecksumMismatchError):
        validate_release_manifest(release_dir)

    # Path traversal attack in manifest
    traversal_manifest = {
        "version": "1.0.0",
        "checksums": {
            "../secret.txt": "abc123",
        },
    }
    manifest_file.write_text(json.dumps(traversal_manifest), encoding="utf-8")
    with pytest.raises(Exception, match="traversal|escapes"):
        validate_release_manifest(release_dir)


def test_pre_migration_backup_verification_via_status_file(tmp_path: Path):
    backup_repo = tmp_path / "backups" / "pgbackrest"
    backup_repo.mkdir(parents=True)

    status_file = backup_repo.parent / "last_backup_status.json"
    status_file.write_text(
        json.dumps(
            {
                "status": "success",
                "stanza": "northstar",
                "type": "full",
                "completed_at": time.time() - 300,
            }
        ),
        encoding="utf-8",
    )

    # Status file in parent directory verifies backup even without dump files
    res = verify_pre_migration_backup(backup_repo, max_age_seconds=86400)
    assert res["status"] == "verified"
    assert res["source"] == "status_file"


def test_pre_migration_backup_verification_rejects_unproven_files(tmp_path: Path):
    backup_repo = tmp_path / "backups" / "pgbackrest"

    # Missing repository
    with pytest.raises(PreMigrationBackupMissingError, match="does not exist"):
        verify_pre_migration_backup(backup_repo)

    backup_repo.mkdir(parents=True)

    # A recently modified arbitrary file is not evidence of a successful physical backup.
    (backup_repo / "recent-looking.dump").write_bytes(b"not a pgBackRest backup")
    with pytest.raises(PreMigrationBackupMissingError, match="status record"):
        verify_pre_migration_backup(backup_repo)

    status_file = backup_repo.parent / "last_backup_status.json"
    status_file.write_text(
        json.dumps(
            {
                "status": "success",
                "stanza": "northstar",
                "type": "full",
                "completed_at": time.time() - 100000,
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(PreMigrationBackupMissingError, match="status record"):
        verify_pre_migration_backup(backup_repo, max_age_seconds=86400)

    _write_recent_backup_status(backup_repo)
    res = verify_pre_migration_backup(backup_repo, max_age_seconds=86400)
    assert res["status"] == "verified"
    assert res["source"] == "status_file"


def test_switch_current_symlink_atomic(tmp_path: Path):
    v1_dir = tmp_path / "v1"
    v1_dir.mkdir()
    (v1_dir / "version.txt").write_text("1.0.0", encoding="utf-8")

    v2_dir = tmp_path / "v2"
    v2_dir.mkdir()
    (v2_dir / "version.txt").write_text("2.0.0", encoding="utf-8")

    current_link = tmp_path / "current"

    # Switch to v1
    switch_current_symlink(v1_dir, current_link)
    assert current_link.is_symlink()
    assert (current_link / "version.txt").read_text(encoding="utf-8") == "1.0.0"

    # Switch to v2
    switch_current_symlink(v2_dir, current_link)
    assert current_link.is_symlink()
    assert (current_link / "version.txt").read_text(encoding="utf-8") == "2.0.0"


def test_deploy_release_success_pipeline(tmp_path: Path):
    backup_repo = tmp_path / "backups"
    backup_repo.mkdir()
    _write_recent_backup_status(backup_repo)

    releases_dir = tmp_path / "releases"
    releases_dir.mkdir()

    v1 = releases_dir / "v1"
    v1.mkdir()
    (v1 / "marker.txt").write_text("v1", encoding="utf-8")

    v2 = releases_dir / "v2"
    v2.mkdir()
    (v2 / "marker.txt").write_text("v2", encoding="utf-8")

    current_link = tmp_path / "current"
    switch_current_symlink(v1, current_link)

    migrations_run = []

    def mock_migrate():
        migrations_run.append("head")
        return True

    services_restarted = []

    def mock_restart():
        services_restarted.append("all")
        return True

    def mock_opener(url: str):
        return DummyHttpResponse(200)

    result = deploy_release(
        new_release_dir=v2,
        current_symlink_path=current_link,
        backup_repo_path=backup_repo,
        health_url="http://127.0.0.1:8000/health/ready",
        run_migrations_fn=mock_migrate,
        restart_services_fn=mock_restart,
        http_opener=mock_opener,
    )

    assert result["status"] == "success"
    assert (current_link / "marker.txt").read_text(encoding="utf-8") == "v2"
    assert migrations_run == ["head"]
    assert services_restarted == ["all"]


def test_deploy_release_rollback_on_health_failure(tmp_path: Path):
    backup_repo = tmp_path / "backups"
    backup_repo.mkdir()
    _write_recent_backup_status(backup_repo)

    releases_dir = tmp_path / "releases"
    releases_dir.mkdir()

    v1 = releases_dir / "v1"
    v1.mkdir()
    (v1 / "marker.txt").write_text("v1", encoding="utf-8")

    v2 = releases_dir / "v2"
    v2.mkdir()
    (v2 / "marker.txt").write_text("v2", encoding="utf-8")

    current_link = tmp_path / "current"
    switch_current_symlink(v1, current_link)

    migrations_run = []

    def mock_migrate():
        migrations_run.append("v2_migration")
        return True

    def failing_opener(url: str):
        return DummyHttpResponse(503)

    with pytest.raises(HealthCheckFailedError, match="rolled back to"):
        deploy_release(
            new_release_dir=v2,
            current_symlink_path=current_link,
            backup_repo_path=backup_repo,
            health_url="http://127.0.0.1:8000/health/ready",
            run_migrations_fn=mock_migrate,
            http_opener=failing_opener,
            max_health_retries=2,
        )

    # Symlink must have rolled back to v1!
    assert (current_link / "marker.txt").read_text(encoding="utf-8") == "v1"

    # Migrations were recorded as run, but NOT rolled back
    assert migrations_run == ["v2_migration"]


def test_deploy_release_aborts_without_switching_if_backup_missing(tmp_path: Path):
    empty_backup_repo = tmp_path / "empty_backups"
    empty_backup_repo.mkdir()

    v1 = tmp_path / "v1"
    v1.mkdir()
    (v1 / "marker.txt").write_text("v1", encoding="utf-8")

    v2 = tmp_path / "v2"
    v2.mkdir()
    (v2 / "marker.txt").write_text("v2", encoding="utf-8")

    current_link = tmp_path / "current"
    switch_current_symlink(v1, current_link)

    with pytest.raises(PreMigrationBackupMissingError):
        deploy_release(
            new_release_dir=v2,
            current_symlink_path=current_link,
            backup_repo_path=empty_backup_repo,
        )

    # Symlink was never touched
    assert (current_link / "marker.txt").read_text(encoding="utf-8") == "v1"


def test_deploy_release_rejects_unbacked_bypass_in_production(tmp_path: Path, monkeypatch):
    empty_backup_repo = tmp_path / "empty_backups"
    empty_backup_repo.mkdir()

    v1 = tmp_path / "v1"
    v1.mkdir()
    (v1 / "marker.txt").write_text("v1", encoding="utf-8")

    v2 = tmp_path / "v2"
    v2.mkdir()
    (v2 / "marker.txt").write_text("v2", encoding="utf-8")

    current_link = tmp_path / "current"
    switch_current_symlink(v1, current_link)

    monkeypatch.setenv("APP_ENV", "production")
    with pytest.raises(Exception, match="production environment"):
        deploy_release(
            new_release_dir=v2,
            current_symlink_path=current_link,
            backup_repo_path=empty_backup_repo,
            allow_unbacked_test_deployment=True,
        )

    # In development environment, allow_unbacked_test_deployment bypasses backup check
    monkeypatch.setenv("APP_ENV", "development")
    res = deploy_release(
        new_release_dir=v2,
        current_symlink_path=current_link,
        backup_repo_path=empty_backup_repo,
        allow_unbacked_test_deployment=True,
        http_opener=lambda url: DummyHttpResponse(200),
    )
    assert res["status"] == "success"
    assert (current_link / "marker.txt").read_text(encoding="utf-8") == "v2"


def test_deploy_release_reverts_symlink_on_service_restart_failure(tmp_path: Path):
    backup_repo = tmp_path / "backups"
    backup_repo.mkdir()
    _write_recent_backup_status(backup_repo)

    v1 = tmp_path / "v1"
    v1.mkdir()
    (v1 / "marker.txt").write_text("v1", encoding="utf-8")

    v2 = tmp_path / "v2"
    v2.mkdir()
    (v2 / "marker.txt").write_text("v2", encoding="utf-8")

    current_link = tmp_path / "current"
    switch_current_symlink(v1, current_link)

    def failing_restart():
        return False

    with pytest.raises(Exception, match="Service restart failed"):
        deploy_release(
            new_release_dir=v2,
            current_symlink_path=current_link,
            backup_repo_path=backup_repo,
            restart_services_fn=failing_restart,
        )

    # Symlink must have been reverted to v1
    assert (current_link / "marker.txt").read_text(encoding="utf-8") == "v1"


def test_deploy_release_reverts_symlink_on_web_health_failure(tmp_path: Path):
    backup_repo = tmp_path / "backups"
    backup_repo.mkdir()
    _write_recent_backup_status(backup_repo)

    v1 = tmp_path / "v1"
    v1.mkdir()
    (v1 / "marker.txt").write_text("v1", encoding="utf-8")

    v2 = tmp_path / "v2"
    v2.mkdir()
    (v2 / "marker.txt").write_text("v2", encoding="utf-8")

    current_link = tmp_path / "current"
    switch_current_symlink(v1, current_link)

    def split_health_opener(url: str):
        if "ready" in url:
            return DummyHttpResponse(200)
        return DummyHttpResponse(500)

    with pytest.raises(HealthCheckFailedError, match="Web frontend"):
        deploy_release(
            new_release_dir=v2,
            current_symlink_path=current_link,
            backup_repo_path=backup_repo,
            health_url="http://127.0.0.1:8000/health/ready",
            web_health_url="http://127.0.0.1:3000",
            http_opener=split_health_opener,
            max_health_retries=2,
        )

    # Symlink must have been reverted to v1
    assert (current_link / "marker.txt").read_text(encoding="utf-8") == "v1"
