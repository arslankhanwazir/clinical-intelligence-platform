import os
from pathlib import Path
from uuid import UUID


class LocalEvidenceStorage:
    """Tenant-scoped local immutable blob store.

    Storage keys contain only canonical UUIDs; caller-supplied filenames and paths are never used.
    The store refuses overwrites and confines every resolved path below the configured root.
    """

    def __init__(self, root: Path) -> None:
        self.root = Path(root).expanduser().resolve()

    @staticmethod
    def _canonical_uuid(value: str) -> str:
        try:
            parsed = UUID(value)
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("storage identifiers must be UUIDs") from exc
        canonical = str(parsed)
        if canonical != value.casefold():
            raise ValueError("storage identifiers must use canonical UUID form")
        return canonical

    def _tenant_directory(self, tenant_id: str) -> Path:
        tenant_uuid = self._canonical_uuid(tenant_id)
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        root_resolved = self.root.resolve(strict=True)
        tenant_dir = root_resolved / tenant_uuid
        tenant_dir.mkdir(mode=0o700, exist_ok=True)
        tenant_resolved = tenant_dir.resolve(strict=True)
        if tenant_resolved.parent != root_resolved:
            raise ValueError("tenant storage directory escaped configured root")
        return tenant_resolved

    def _resolve_key(self, storage_key: str) -> Path:
        parts = storage_key.split("/")
        if len(parts) != 2 or not parts[1].endswith(".pdf"):
            raise ValueError("invalid evidence storage key")
        tenant_id = self._canonical_uuid(parts[0])
        source_version_id = self._canonical_uuid(parts[1][:-4])
        tenant_dir = self._tenant_directory(tenant_id)
        candidate = tenant_dir / f"{source_version_id}.pdf"
        resolved_parent = candidate.parent.resolve(strict=True)
        if resolved_parent != self.root.resolve(strict=True) / tenant_id:
            raise ValueError("evidence storage key escaped configured root")
        return candidate

    def store_pdf(self, tenant_id: str, source_version_id: str, content: bytes) -> str:
        if not content:
            raise ValueError("cannot store an empty evidence document")
        tenant_uuid = self._canonical_uuid(tenant_id)
        source_uuid = self._canonical_uuid(source_version_id)
        tenant_dir = self._tenant_directory(tenant_uuid)
        target = tenant_dir / f"{source_uuid}.pdf"

        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        if hasattr(os, "O_BINARY"):
            flags |= os.O_BINARY

        descriptor = os.open(target, flags, 0o600)
        try:
            with os.fdopen(descriptor, "wb", closefd=True) as output:
                view = memoryview(content)
                written = 0
                while written < len(view):
                    count = output.write(view[written:])
                    if count is None or count <= 0:
                        raise OSError("evidence document write did not complete")
                    written += count
                output.flush()
                os.fsync(output.fileno())
        except Exception:
            try:
                target.unlink(missing_ok=True)
            except OSError:
                pass
            raise

        return f"{tenant_uuid}/{source_uuid}.pdf"

    def read_pdf(self, storage_key: str) -> bytes:
        target = self._resolve_key(storage_key)
        if target.is_symlink():
            raise ValueError("symbolic links are not valid evidence objects")
        return target.read_bytes()

    def delete_pdf(self, storage_key: str) -> None:
        """Internal compensation only; no user-facing delete operation is exposed."""
        target = self._resolve_key(storage_key)
        if target.is_symlink():
            raise ValueError("symbolic links are not valid evidence objects")
        target.unlink(missing_ok=True)
