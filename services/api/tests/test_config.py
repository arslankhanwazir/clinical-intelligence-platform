import pytest
from pydantic import ValidationError

from app.core.config import PROJECT_ROOT, Settings


def test_production_rejects_sqlite():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production", database_url="sqlite:///./local.db")


def test_production_requires_oidc():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            database_url="postgresql+psycopg://northstar:secret@localhost/northstar",
        )


def test_production_requires_explicit_mfa_acr_allowlist():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            database_url="postgresql+psycopg://northstar:secret@localhost/northstar",
            oidc_issuer="https://id.example.test/realms/northstar",
            oidc_jwks_url="https://id.example.test/realms/northstar/protocol/openid-connect/certs",
            oidc_audience="northstar-api",
        )


def test_production_rejects_placeholder_mfa_acr_allowlist():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            database_url="postgresql+psycopg://northstar:secret@localhost/northstar",
            oidc_issuer="https://id.example.test/realms/northstar",
            oidc_jwks_url="https://id.example.test/realms/northstar/protocol/openid-connect/certs",
            oidc_audience="northstar-api",
            oidc_privileged_acr_values=["REPLACE_WITH_VERIFIED_KEYCLOAK_ACR"],
        )


def test_relative_sqlite_database_url_is_resolved_from_repository_root():
    settings = Settings(_env_file=None, database_url="sqlite:///./data/path-check.sqlite3")
    expected = (PROJECT_ROOT / "data" / "path-check.sqlite3").resolve().as_posix()
    assert settings.database_url.get_secret_value() == "sqlite:///" + expected


def test_ai_gateway_is_disabled_by_default():
    settings = Settings(_env_file=None)
    assert settings.ai_gateway_enabled is False
    assert settings.ollama_model is None


def test_ai_gateway_requires_local_model_and_development_environment():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ai_gateway_enabled=True, app_env="development")
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            ai_gateway_enabled=True,
            app_env="production",
            ollama_model="llama3.2:3b",
        )


@pytest.mark.parametrize(
    "url",
    [
        "https://127.0.0.1:11434",
        "http://10.0.0.5:11434",
        "http://ollama.internal:11434",
        "http://127.0.0.1:11434/proxy",
        "http://user:pass@127.0.0.1:11434",
        "http://127.0.0.1:70000",
        "http://127.0.0.1:not-a-port",
    ],
)
def test_ollama_endpoint_rejects_non_loopback_or_unsafe_urls(url):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ollama_base_url=url)


def test_ollama_endpoint_accepts_loopback_only():
    settings = Settings(_env_file=None, ollama_base_url="http://localhost:11434/")
    assert settings.ollama_base_url == "http://localhost:11434"


def test_production_requires_explicit_finalise_step_up_acr_allowlist():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            database_url="postgresql+psycopg://northstar:secret@localhost/northstar",
            evidence_storage_dir="/var/lib/northstar/evidence",
            oidc_issuer="https://id.example.test/realms/northstar",
            oidc_jwks_url="https://id.example.test/realms/northstar/protocol/openid-connect/certs",
            oidc_audience="northstar-api",
            oidc_privileged_acr_values=["2"],
        )


def test_production_rejects_placeholder_finalise_step_up_acr_allowlist():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            database_url="postgresql+psycopg://northstar:secret@localhost/northstar",
            evidence_storage_dir="/var/lib/northstar/evidence",
            oidc_issuer="https://id.example.test/realms/northstar",
            oidc_jwks_url="https://id.example.test/realms/northstar/protocol/openid-connect/certs",
            oidc_audience="northstar-api",
            oidc_privileged_acr_values=["2"],
            oidc_finalise_step_up_acr_values=["REPLACE_WITH_VERIFIED_STEP_UP_ACR"],
        )


def test_non_production_step_up_acr_defaults_to_privileged_acr_values():
    settings = Settings(
        _env_file=None,
        app_env="test",
        oidc_privileged_acr_values="mfa-a, mfa-b",
    )
    assert settings.oidc_finalise_step_up_acr_values == ["mfa-a", "mfa-b"]
