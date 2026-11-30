"""Loads and strictly validates YAML scheme rules, kiosks, rejections, and i18n packs."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any

import yaml


class RuleValidationError(ValueError):
    """Raised when a scheme YAML violates required schema or source_url CI invariants."""


def load_yaml_file(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def validate_scheme_dict(scheme: dict[str, Any], file_name: str = "<memory>") -> dict[str, Any]:
    required_keys = [
        "id", "name_en", "name_hi", "level", "source_url",
        "last_verified", "eligibility_rules", "required_documents",
    ]
    for key in required_keys:
        if key not in scheme or scheme[key] in (None, "", []):
            raise RuleValidationError(f"{file_name}: missing required key '{key}'")

    url = str(scheme["source_url"]).strip()
    if not (url.startswith("https://") or url.startswith("http://")):
        raise RuleValidationError(f"{file_name}: invalid source_url '{url}'")

    try:
        verified_date = date.fromisoformat(str(scheme["last_verified"]))
    except ValueError as exc:
        raise RuleValidationError(
            f"{file_name}: last_verified must be YYYY-MM-DD, got '{scheme['last_verified']}'"
        ) from exc

    scheme["_verified_date"] = verified_date
    return scheme


def is_rule_stale(scheme: dict[str, Any], max_age_days: int = 90, today: date | None = None) -> bool:
    ref_today = today or datetime.now().date()
    verified = scheme.get("_verified_date")
    if not isinstance(verified, date):
        verified = date.fromisoformat(str(scheme["last_verified"]))
    return (ref_today - verified).days > max_age_days


class KnowledgeBase:
    """Immutable runtime bundle of YAML schemes, kiosks, rejections, mock statuses, and i18n packs."""

    def __init__(self, data_dir: Path, stale_rule_days: int = 90):
        self.data_dir = Path(data_dir)
        self.stale_rule_days = stale_rule_days
        self.schemes: list[dict[str, Any]] = self._load_schemes()
        self.kiosks: list[dict[str, Any]] = load_yaml_file(self.data_dir / "kiosks_rajasthan.yaml")["kiosks"]
        self.rejection_reasons: dict[str, dict[str, Any]] = load_yaml_file(
            self.data_dir / "rejection_reasons.yaml"
        )["reasons"]
        self.mock_applications: dict[str, dict[str, Any]] = load_yaml_file(
            self.data_dir / "mock_applications.yaml"
        )["applications"]
        self.i18n: dict[str, dict[str, str]] = self._load_i18n()

    def _load_schemes(self) -> list[dict[str, Any]]:
        schemes_dir = self.data_dir / "schemes"
        loaded = []
        for path in sorted(schemes_dir.glob("*.yaml")):
            raw = load_yaml_file(path)
            loaded.append(validate_scheme_dict(raw, path.name))
        if not loaded:
            raise RuleValidationError(f"No scheme YAML files found in {schemes_dir}")
        return loaded

    def _load_i18n(self) -> dict[str, dict[str, str]]:
        packs: dict[str, dict[str, str]] = {}
        for path in sorted((self.data_dir / "i18n").glob("*.yaml")):
            pack = load_yaml_file(path)
            packs[str(pack["code"])] = pack
        return packs

    def t(self, lang: str, key: str) -> str:
        pack = self.i18n.get(lang) or self.i18n["hi"]
        return pack.get(key) or self.i18n["hi"].get(key, key)

    def get_scheme_by_id(self, scheme_id: str) -> dict[str, Any] | None:
        for s in self.schemes:
            if s["id"] == scheme_id:
                return s
        return None
