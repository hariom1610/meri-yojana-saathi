"""Loads and strictly validates YAML scheme rules, kiosks, rejections, and i18n packs."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover - fallback for minimal test sandboxes without PyYAML
    yaml = None


class RuleValidationError(ValueError):
    """Raised when a scheme YAML violates required schema or source_url CI invariants."""


def _parse_scalar(val: str) -> Any:
    v = val.strip()
    if v in {"null", "Null", "NULL", "~", ""}:
        return None
    if v in {"true", "True", "TRUE"}:
        return True
    if v in {"false", "False", "FALSE"}:
        return False
    if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
        return v[1:-1]
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(item) for item in inner.split(",")]
    try:
        if "." in v:
            return float(v)
        return int(v)
    except ValueError:
        return v


def _fallback_yaml_load(text: str) -> Any:
    """Minimal indentation-based YAML loader supporting dicts, lists, and scalars."""
    raw_lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        raw_lines.append((indent, stripped))

    def parse_block(idx: int, min_indent: int) -> tuple[Any, int]:
        if idx >= len(raw_lines):
            return {}, idx
        indent, content = raw_lines[idx]
        if content.startswith("- "):
            items = []
            while idx < len(raw_lines):
                cur_indent, cur_content = raw_lines[idx]
                if cur_indent < indent or (cur_indent == indent and not cur_content.startswith("- ")):
                    break
                if cur_indent > indent:
                    break
                rest = cur_content[2:].strip()
                idx += 1
                if ":" in rest and not rest.startswith(('"', "'")):
                    k, _, v = rest.partition(":")
                    k = k.strip().strip('"').strip("'")
                    item_dict: dict[str, Any] = {}
                    if v.strip():
                        item_dict[k] = _parse_scalar(v)
                    else:
                        sub, idx = parse_block(idx, cur_indent + 1)
                        item_dict[k] = sub
                    while idx < len(raw_lines) and raw_lines[idx][0] > cur_indent:
                        sub_indent, sub_line = raw_lines[idx]
                        if sub_line.startswith("- "):
                            break
                        sk, _, sv = sub_line.partition(":")
                        sk = sk.strip().strip('"').strip("'")
                        idx += 1
                        if sv.strip():
                            item_dict[sk] = _parse_scalar(sv)
                        else:
                            sub_val, idx = parse_block(idx, sub_indent + 1)
                            item_dict[sk] = sub_val
                    items.append(item_dict)
                else:
                    items.append(_parse_scalar(rest))
            return items, idx
        else:
            mapping: dict[str, Any] = {}
            while idx < len(raw_lines):
                cur_indent, cur_content = raw_lines[idx]
                if cur_indent < min_indent or cur_indent < indent:
                    break
                if cur_indent > indent or cur_content.startswith("- "):
                    break
                k, _, v = cur_content.partition(":")
                k = k.strip().strip('"').strip("'")
                idx += 1
                if v.strip():
                    mapping[k] = _parse_scalar(v)
                else:
                    if idx < len(raw_lines) and raw_lines[idx][0] > cur_indent:
                        sub, idx = parse_block(idx, cur_indent + 1)
                        mapping[k] = sub
                    else:
                        mapping[k] = None
            return mapping, idx

    result, _ = parse_block(0, 0)
    return result


def load_yaml_file(path: Path) -> Any:
    text = path.read_text(encoding="utf-8")
    if yaml is not None:
        return yaml.safe_load(text)
    return _fallback_yaml_load(text)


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
