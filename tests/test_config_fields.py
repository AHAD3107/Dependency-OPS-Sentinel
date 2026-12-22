"""Every documented setting is read by the code, and old config files still load."""

import importlib
import re
from pathlib import Path

import pytest
import yaml
from pydantic import BaseModel

from dos_sentinel.config import Config, load_config

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "dos_sentinel"

# Read by cloud SDKs rather than by DOS itself
SDK_PREFIXES = ("AWS_", "AZURE_", "GOOGLE_", "GCP_")


def _unknown_keys(data, model, prefix=""):
    unknown = []
    for key, value in data.items():
        field = model.model_fields.get(key)
        if field is None:
            unknown.append(prefix + key)
            continue
        annotation = field.annotation
        if isinstance(value, dict) and isinstance(annotation, type):
            if issubclass(annotation, BaseModel):
                unknown += _unknown_keys(value, annotation, f"{prefix}{key}.")
    return unknown


def test_example_config_has_only_known_keys():
    example = yaml.safe_load((ROOT / "config.example.yaml").read_text())
    assert _unknown_keys(example, Config) == []


def test_example_env_lists_only_variables_the_code_reads():
    source = "\n".join(p.read_text(encoding="utf-8") for p in SRC.rglob("*.py"))
    names = re.findall(r"^#?\s*([A-Z][A-Z0-9_]+)=", (ROOT / ".env.example").read_text(), re.M)
    unread = [n for n in names if not n.startswith(SDK_PREFIXES) and f'"{n}"' not in source]
    assert names and unread == []


@pytest.mark.parametrize("section", ["database", "cache", "rate_limiting"], ids=lambda s: f"no-{s}")
def test_unused_sections_removed(section):
    assert section not in Config.model_fields


def test_unused_fields_removed():
    config = Config()
    assert set(type(config.auth).model_fields) == {"enabled", "api_key"}
    assert set(type(config.features).model_fields) == {"enable_auto_remediation"}
    assert set(type(config.alerting).model_fields) == {"enabled"}
    assert set(type(config.ml_models).model_fields) == {"anomaly_detection", "analyzer"}
    assert set(type(config.ml_models.anomaly_detection).model_fields) == {"model_path"}
    assert "input_dim" not in type(config.ml_models.analyzer).model_fields
    assert "version" not in type(config.openapi).model_fields
    assert "health_check_interval" not in type(config.monitoring).model_fields
    for section in (config.kubernetes, config.cloud_metrics):
        assert not {"metrics", "scan_interval"} & set(type(section).model_fields)


def test_old_config_file_still_loads(tmp_path, monkeypatch):
    for var in ("AUTH_SECRET_KEY", "DATABASE_URL", "REDIS_URL", "APP_ENV"):
        monkeypatch.delenv(var, raising=False)
    old = {
        "auth": {"enabled": True, "api_key": "k", "secret_key": "s", "algorithm": "HS256"},
        "database": {"url": "sqlite:///./dos.db"},
        "cache": {"enabled": True, "backend": "redis"},
        "rate_limiting": {"enabled": True},
        "features": {"enable_anomaly_detection": False, "enable_auto_remediation": False},
        "ml_models": {"anomaly_detection": {"model_path": "m.pt", "threshold": 0.9}},
        "openapi": {"version": "9.9.9"},
    }
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(old))
    config = load_config(str(path), env_file=str(tmp_path / "missing.env"))
    assert config.auth.api_key == "k"
    assert config.ml_models.anomaly_detection.model_path == "m.pt"


def test_production_no_longer_requires_a_secret_key():
    config = Config(app={"environment": "production"}, auth={"enabled": True, "api_key": "k"})
    assert config.security_problems() == []


def test_dead_code_removed():
    import dos_sentinel.api.app as app_module

    assert not hasattr(app_module, "temporal_analyzer")
    assert not hasattr(app_module, "StaticFiles")
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("dos_sentinel.core.anomaly_detector")
