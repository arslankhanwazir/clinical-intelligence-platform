"""Release and deployment manager for single-site Linux environments.

Provides release artifact validation, pre-migration backup verification,
atomic symlink switching, post-deployment readiness health checks,
and safe release rollback.

Important:
Automated rollback only switches application code and static assets.
Database schema migrations are never automatically downgraded or truncated;
schema remediation requires manual DBA review and restore drills.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from pathlib import Path
import time
from typing import Any, Callable, Dict, Optional
import httpx

logger = logging.getLogger("northstar.release_manager")


class ReleaseError(Exception):
    """Base exception for release management failures."""


class PreMigrationBackupMissingError(ReleaseError):
    """Raised when pre-migration database backup check fails."""


class HealthCheckFailedError(ReleaseError):
    """Raised when post-deployment readiness health check fails."""


class ChecksumMismatchError(ReleaseError):
    """Raised when release artifact SHA-256 does not match manifest."""


def calculate_sha256(file_path: Path) -> str:
    """Compute SHA-256 digest of a file in streaming chunks."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def validate_release_manifest(
    release_dir: Path,
    manifest_name: str = "manifest.json",
) -> Dict[str, Any]:
    """Validate release directory structure and manifest SHA-256 entries.

    Returns the parsed manifest dictionary if valid.
    """
    manifest_path = release_dir / manifest_name
    if not manifest_path.is_file():
        raise ReleaseError(f"Release manifest not found: {manifest_path}")

    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)
    except Exception as exc:
        raise ReleaseError(f"Failed to parse manifest JSON: {exc}") from exc

    checksums: Dict[str, str] = manifest.get("checksums", {})
    if not checksums:
        raise ReleaseError(f"Manifest contains no checksum entries: {manifest_path}")

    resolved_release_dir = release_dir.resolve()
    for rel_path, expected_hash in checksums.items():
        p = Path(rel_path)
        if p.is_absolute() or ".." in p.parts:
            raise ReleaseError(f"Illegal path traversal in manifest entry: {rel_path}")

        target_file = (release_dir / rel_path).resolve()
        try:
            target_file.relative_to(resolved_release_dir)
        except ValueError:
            raise ReleaseError(f"Path escapes release directory: {rel_path}")

        if not target_file.is_file():
            raise ReleaseError(f"Missing release file specified in manifest: {rel_path}")
        actual_hash = calculate_sha256(target_file)
        if actual_hash.lower() != expected_hash.lower():
            raise ChecksumMismatchError(
                f"Checksum mismatch for {rel_path}: expected {expected_hash}, got {actual_hash}"
            )

    return manifest


def verify_pre_migration_backup(
    backup_repo_path: Path,
    max_age_seconds: int = 86400,
) -> Dict[str, Any]:
    """Require a recent successful pgBackRest status record before migrations.

    Arbitrary recently modified files in the repository are not proof of a
    completed physical backup. The status record is written only after the
    pgBackRest backup command exits successfully.
    """
    if not backup_repo_path.is_dir():
        raise PreMigrationBackupMissingError(
            f"Backup repository path does not exist: {backup_repo_path}. "
            "A pre-migration pgBackRest backup is required."
        )

    now = time.time()
    candidates = (
        backup_repo_path / "last_backup_status.json",
        backup_repo_path.parent / "last_backup_status.json",
    )
    for candidate in candidates:
        if not candidate.is_file():
            continue
        try:
            with open(candidate, "r", encoding="utf-8") as f:
                st = json.load(f)
        except (OSError, json.JSONDecodeError):
            continue

        completed_at = st.get("completed_at")
        if (
            st.get("status") != "success"
            or st.get("stanza") != "northstar"
            or st.get("type") not in ("full", "diff", "incr")
            or not isinstance(completed_at, (int, float))
            or isinstance(completed_at, bool)
        ):
            continue

        age_seconds = now - float(completed_at)
        if 0 <= age_seconds <= max_age_seconds:
            return {
                "status": "verified",
                "source": "status_file",
                "status_file": str(candidate),
                "age_seconds": round(age_seconds, 1),
            }

    raise PreMigrationBackupMissingError(
        "No recent successful pgBackRest backup status record was found. "
        "Repository files or directory modification times alone are not accepted as backup proof."
    )


def switch_current_symlink(
    target_dir: Path,
    symlink_path: Path,
) -> None:
    """Atomically switch the active release symlink to target_dir.

    Uses a temporary symlink and atomic rename to guarantee zero-downtime
    directory reference transition on POSIX systems.
    """
    if not target_dir.is_dir():
        raise ReleaseError(f"Target release directory does not exist: {target_dir}")

    parent_dir = symlink_path.parent
    parent_dir.mkdir(parents=True, exist_ok=True)

    # Create temporary symlink in the same directory
    tmp_symlink = parent_dir / f".tmp_symlink_{os.getpid()}_{time.time_ns()}"
    try:
        if tmp_symlink.is_symlink() or tmp_symlink.exists():
            tmp_symlink.unlink()

        # Create new link pointing to target_dir
        os.symlink(str(target_dir), str(tmp_symlink))

        # Atomically replace symlink_path
        # On POSIX, os.replace is atomic for symlinks.
        # On Windows, os.replace cannot replace an existing directory symlink directly,
        # so we unlink the existing symlink first on Windows.
        if os.name == "nt" and (symlink_path.is_symlink() or symlink_path.exists()):
            try:
                symlink_path.unlink()
            except OSError:
                pass
        os.replace(str(tmp_symlink), str(symlink_path))
    finally:
        if tmp_symlink.is_symlink() or tmp_symlink.exists():
            try:
                tmp_symlink.unlink()
            except OSError:
                pass


def check_health_readiness(
    health_url: str = "http://127.0.0.1:8000/health/ready",
    max_retries: int = 5,
    retry_delay_seconds: float = 1.0,
    http_opener: Optional[Callable[[str], Any]] = None,
) -> bool:
    """Verify that the newly deployed application is healthy and ready to serve traffic.

    Polls health_url. Returns True if status 200 is returned within max_retries.
    """
    for attempt in range(1, max_retries + 1):
        try:
            if http_opener:
                resp = http_opener(health_url)
                if (
                    getattr(resp, "status", None) == 200
                    or getattr(resp, "status_code", None) == 200
                ):
                    return True
            else:
                response = httpx.get(
                    health_url,
                    headers={"User-Agent": "Northstar-Release-Manager/1.0"},
                    timeout=5.0,
                    follow_redirects=False,
                    trust_env=False,
                )
                if response.status_code == 200:
                    return True
        except (httpx.HTTPError, OSError) as exc:
            # Avoid logging exception messages because they may embed request URLs.
            logger.warning(
                "Health readiness check attempt %d/%d failed (%s)",
                attempt,
                max_retries,
                type(exc).__name__,
            )
        if attempt < max_retries:
            time.sleep(retry_delay_seconds)

    return False


def deploy_release(
    new_release_dir: Path,
    current_symlink_path: Path,
    backup_repo_path: Optional[Path] = None,
    health_url: str = "http://127.0.0.1:8000/health/ready",
    web_health_url: Optional[str] = None,
    run_migrations_fn: Optional[Callable[[], bool]] = None,
    restart_services_fn: Optional[Callable[[], bool]] = None,
    http_opener: Optional[Callable[[str], Any]] = None,
    max_health_retries: int = 5,
    allow_unbacked_test_deployment: bool = False,
    validate_manifest: bool = True,
) -> Dict[str, Any]:
    """Execute complete deployment pipeline with automated rollback on failure.

    Pipeline stages:
    1. Validate release directory and manifest checksums.
    2. Check pre-migration database backup.
    3. Run database migrations (if requested).
    4. Record previous release target.
    5. Switch symlink to new release.
    6. Restart application services.
    7. Perform post-deployment readiness health check (API and Web).
    8. If health check fails: atomically rollback symlink to previous release,
       restart services, and raise HealthCheckFailedError.
       (Note: database migrations are NOT automatically reverted).
    """
    if not new_release_dir.is_dir():
        raise ReleaseError(f"Release directory not found: {new_release_dir}")

    # Validate manifest if present
    if validate_manifest and (new_release_dir / "manifest.json").is_file():
        validate_release_manifest(new_release_dir)

    # Check pre-migration backup
    if backup_repo_path is not None:
        if allow_unbacked_test_deployment:
            env_name = os.environ.get(
                "APP_ENV", os.environ.get("NODE_ENV", os.environ.get("NORTHSTAR_ENV", ""))
            ).lower()
            if env_name in ("production", "prod"):
                raise ReleaseError(
                    "Cannot bypass pre-migration backup check in production environment."
                )
            logger.warning(
                "Bypassing pre-migration backup verification for non-production environment."
            )
        else:
            verify_pre_migration_backup(backup_repo_path)

    # Record previous release target
    previous_target: Optional[Path] = None
    if current_symlink_path.is_symlink():
        try:
            target_str = os.readlink(str(current_symlink_path))
            previous_target = Path(target_str)
        except OSError:
            previous_target = None
    elif current_symlink_path.exists():
        # It's a directory, not a symlink
        previous_target = current_symlink_path

    # If this is a real application release, migrations are mandatory.
    migrations_dir = new_release_dir / "services" / "api" / "alembic"
    if migrations_dir.is_dir() and run_migrations_fn is None:
        raise ReleaseError(
            "Alembic migration runner is required for this release. Halting deployment."
        )

    if run_migrations_fn is not None:
        migration_success = run_migrations_fn()
        if not migration_success:
            raise ReleaseError("Database migration step failed. Halting deployment.")

    # Switch symlink
    switch_current_symlink(new_release_dir, current_symlink_path)

    # Restart services
    if restart_services_fn is not None:
        restart_success = restart_services_fn()
        if not restart_success:
            # Revert symlink immediately
            if previous_target and previous_target.exists():
                switch_current_symlink(previous_target, current_symlink_path)
            raise ReleaseError("Service restart failed. Reverted symlink to previous release.")

    # Health check
    healthy_api = check_health_readiness(
        health_url=health_url,
        max_retries=max_health_retries,
        http_opener=http_opener,
    )
    healthy_web = True
    if healthy_api and web_health_url:
        healthy_web = check_health_readiness(
            health_url=web_health_url,
            max_retries=max_health_retries,
            http_opener=http_opener,
        )

    if not (healthy_api and healthy_web):
        failed_component = "API readiness" if not healthy_api else "Web frontend"
        # Automated rollback of symlink
        rollback_occurred = False
        if previous_target and previous_target.exists():
            switch_current_symlink(previous_target, current_symlink_path)
            if restart_services_fn is not None:
                restart_services_fn()
            rollback_occurred = True

        raise HealthCheckFailedError(
            f"Post-deployment health readiness check failed ({failed_component}). "
            f"Release symlink was {'rolled back to ' + str(previous_target) if rollback_occurred else 'not rolled back (no previous release)'}. "
            "WARNING: Database migrations were NOT automatically reversed to prevent data corruption. "
            "Consult docs/operations/upgrade-and-rollback.md for database restore or manual revision steps."
        )

    return {
        "status": "success",
        "active_release": str(new_release_dir),
        "previous_release": str(previous_target) if previous_target else None,
        "database_migrations_applied": run_migrations_fn is not None,
    }
