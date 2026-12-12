import ipaddress
import re
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[4]


def _resolve_database_url(value):
    raw = value.get_secret_value() if isinstance(value, SecretStr) else value
    if not isinstance(raw, str) or not raw.startswith("sqlite:///"):
        return value

    raw_path = raw[len("sqlite:///") :]
    if raw_path in {":memory:", ""} or raw_path.startswith("file:"):
        return value

    path = Path(raw_path)
    if not path.is_absolute():
        path = (PROJECT_ROOT / path).resolve()
    return "sqlite:///" + path.as_posix()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        validate_default=True,
    )

    app_name: str = "SYNTELIO Clinical Intelligence API"
    app_env: Literal["development", "test", "staging", "production"] = "development"
    database_url: SecretStr = SecretStr("sqlite:///./data/northstar_dev.sqlite3")

    oidc_issuer: str | None = None
    oidc_jwks_url: str | None = None
    oidc_audience: str | None = None
    oidc_client_id: str = "northstar-api"
    oidc_privileged_acr_values: list[str] = Field(default_factory=lambda: ["2"])
    oidc_finalise_step_up_acr_values: list[str] = Field(default_factory=lambda: ["2"])
    oidc_jwks_timeout_seconds: int = Field(default=5, ge=1, le=20)
    jwt_leeway_seconds: int = Field(default=30, ge=0, le=120)

    api_rate_limit_requests_per_minute: int = Field(default=120, ge=1, le=10000)
    api_rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)

    evidence_storage_dir: Path = PROJECT_ROOT / "data" / "evidence"
    evidence_max_upload_bytes: int = Field(default=25_000_000, ge=1024, le=250_000_000)
    evidence_max_pages: int = Field(default=1000, ge=1, le=10000)
    evidence_max_chunk_chars: int = Field(default=1200, ge=100, le=20000)

    # M8 is local-only and disabled by default. Never point this at an external model host.
    ai_gateway_enabled: bool = False
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str | None = Field(default=None, max_length=120)
    ai_gateway_timeout_seconds: int = Field(default=120, ge=5, le=600)
    ai_gateway_max_predict_tokens: int = Field(default=512, ge=32, le=4096)

    # External credentials are used only by the explicit non-clinical provider smoke-test CLI.
    # They are deliberately not wired into the clinical AI draft endpoint.
    gemini_api_key: SecretStr | None = None
    gemini_model: str = Field(default="gemini-3.8-flash", max_length=120)
    xai_api_key: SecretStr | None = None
    xai_model: str = Field(default="grok-4.7", max_length=120)

    @field_validator("database_url", mode="before")
    @classmethod
    def stable_sqlite_location(cls, value):
        return _resolve_database_url(value)

    @field_validator("evidence_storage_dir", mode="before")
    @classmethod
    def stable_evidence_storage_location(cls, value):
        return Path(value).expanduser().resolve()

    @field_validator("ollama_base_url")
    @classmethod
    def require_loopback_ollama_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        host = parsed.hostname
        try:
            port = parsed.port
        except ValueError as exc:
            raise ValueError("Ollama URL must include a valid TCP port") from exc
        is_loopback = host == "localhost"
        if host:
            try:
                is_loopback = is_loopback or ipaddress.ip_address(host).is_loopback
            except ValueError:
                pass
        if (
            parsed.scheme != "http"
            or port is None
            or not 1 <= port <= 65535
            or not is_loopback
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Ollama must use a plain HTTP loopback URL only")
        return value.rstrip("/")

    @field_validator("ollama_model")
    @classmethod
    def validate_ollama_model_name(cls, value: str | None) -> str | None:
        if value is not None and not re.fullmatch(r"[A-Za-z0-9._:/-]{1,120}", value):
            raise ValueError("Ollama model must be a simple local model tag")
        return value

    @field_validator(
        "oidc_privileged_acr_values", "oidc_finalise_step_up_acr_values", mode="before"
    )
    @classmethod
    def parse_acr_values(cls, value):
        if isinstance(value, str):
            return [part.strip() for part in value.split(",") if part.strip()]
        return value

    @model_validator(mode="after")
    def production_configuration_must_be_explicit(self):
        if self.ai_gateway_enabled:
            if self.app_env not in {"development", "test"}:
                raise ValueError("AI draft gateway is restricted to synthetic development/test")
            if not self.ollama_model:
                raise ValueError(
                    "AI draft gateway requires an explicitly configured local Ollama model"
                )
        if self.app_env != "production":
            if "oidc_finalise_step_up_acr_values" not in self.model_fields_set:
                self.oidc_finalise_step_up_acr_values = list(self.oidc_privileged_acr_values)
        if self.app_env == "production":
            if "evidence_storage_dir" not in self.model_fields_set:
                raise ValueError(
                    "Production requires an explicitly configured evidence storage directory"
                )
            if not self.evidence_storage_dir.is_absolute():
                raise ValueError("Production evidence storage directory must be absolute")
            db_url = self.database_url.get_secret_value()
            if not db_url.startswith("postgresql+psycopg://"):
                raise ValueError("Production requires PostgreSQL via postgresql+psycopg://")
            if not all((self.oidc_issuer, self.oidc_jwks_url, self.oidc_audience)):
                raise ValueError("Production requires OIDC issuer, JWKS URL and audience")
            if "oidc_privileged_acr_values" not in self.model_fields_set:
                raise ValueError(
                    "Production requires an explicitly verified privileged MFA ACR allow-list"
                )
            if not self.oidc_privileged_acr_values or any(
                value.upper().startswith("REPLACE_") for value in self.oidc_privileged_acr_values
            ):
                raise ValueError(
                    "Production requires the actual ACR value(s) verified with the identity provider"
                )
            if "oidc_finalise_step_up_acr_values" not in self.model_fields_set:
                raise ValueError(
                    "Production requires an explicitly verified finalise step-up ACR allow-list"
                )
            if not self.oidc_finalise_step_up_acr_values or any(
                value.upper().startswith("REPLACE_")
                for value in self.oidc_finalise_step_up_acr_values
            ):
                raise ValueError(
                    "Production requires the actual finalise step-up ACR value(s) verified with the identity provider"
                )
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
