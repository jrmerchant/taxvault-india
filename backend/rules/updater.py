"""
Local-First Rule Pack Updater (Zero User Data Leaves the Machine)
- Bundled rules come from backend/rules/ty_2026_27.py
- Optional local overrides are stored in ~/.taxvault/rules/ty_2026_27.json
- Remote checks are STRICTLY OPT-IN (no URL = zero outbound network calls),
  anonymous read-only GET, and SHA-256 verified before saving.
"""
import hashlib
import json
import os
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional

from .ty_2026_27 import TAX_RULES_2026_27

OVERRIDE_DIR = Path.home() / ".taxvault" / "rules"
OVERRIDE_FILE = OVERRIDE_DIR / "ty_2026_27.json"
REQUIRED_TOP_KEYS = {"taxYear", "taxSlabs", "sections"}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _validate_rules(data: Dict[str, Any]) -> None:
    if not isinstance(data, dict):
        raise ValueError("Rules payload must be a JSON object")
    missing = REQUIRED_TOP_KEYS - set(data.keys())
    if missing:
        raise ValueError(f"Rules payload missing required keys: {sorted(missing)}")
    slabs = data.get("taxSlabs", {})
    if "newRegime" not in slabs or "oldRegime" not in slabs:
        raise ValueError("taxSlabs must define both newRegime and oldRegime")


def load_active_rules() -> Dict[str, Any]:
    """Return active tax rules + provenance metadata (never makes network calls)."""
    if OVERRIDE_FILE.exists():
        raw = OVERRIDE_FILE.read_bytes()
        data = json.loads(raw.decode("utf-8"))
        _validate_rules(data)
        return {
            "source": "local_override",
            "path": str(OVERRIDE_FILE),
            "sha256": _sha256_bytes(raw),
            "rules": data,
        }

    bundled_bytes = json.dumps(TAX_RULES_2026_27, sort_keys=True).encode("utf-8")
    return {
        "source": "bundled",
        "path": "backend/rules/ty_2026_27.py",
        "sha256": _sha256_bytes(bundled_bytes),
        "rules": TAX_RULES_2026_27,
    }


def import_rules_json(raw_bytes: bytes, expected_sha256: Optional[str] = None) -> Dict[str, Any]:
    """Validate, verify optional SHA-256, and save a local rules override JSON."""
    actual_sha = _sha256_bytes(raw_bytes)
    if expected_sha256 and actual_sha.lower() != expected_sha256.strip().lower():
        raise ValueError(f"SHA-256 mismatch: expected {expected_sha256}, got {actual_sha}")

    data = json.loads(raw_bytes.decode("utf-8"))
    _validate_rules(data)

    OVERRIDE_DIR.mkdir(parents=True, exist_ok=True)
    OVERRIDE_FILE.write_bytes(raw_bytes)
    return {
        "status": "updated",
        "source": "local_override",
        "path": str(OVERRIDE_FILE),
        "sha256": actual_sha,
        "tax_year": data.get("taxYear"),
    }


def check_remote_manifest(manifest_url: Optional[str] = None, timeout: int = 8) -> Dict[str, Any]:
    """
    Opt-in anonymous read-only pull of a static rules manifest JSON.
    Manifest format: {"taxYear": "2026-27", "rulesUrl": "https://...", "sha256": "..."}
    Does NOT send any user data, PAN, cookies, or telemetry.
    """
    url = (manifest_url or os.environ.get("TAXVAULT_RULES_MANIFEST_URL", "")).strip()
    if not url:
        return {
            "status": "offline_mode",
            "message": "No manifest URL configured. App uses local bundled/imported rules only.",
        }
    if not url.startswith("https://"):
        raise ValueError("Remote rules manifest URL must use https://")

    req = urllib.request.Request(url, headers={"User-Agent": "TaxVault-Rules-Pull/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        manifest = json.loads(resp.read().decode("utf-8"))

    rules_url = str(manifest.get("rulesUrl", "")).strip()
    expected_sha = str(manifest.get("sha256", "")).strip()
    if not rules_url.startswith("https://") or not expected_sha:
        raise ValueError("Manifest must include https:// rulesUrl and sha256")

    r_req = urllib.request.Request(rules_url, headers={"User-Agent": "TaxVault-Rules-Pull/1.0"})
    with urllib.request.urlopen(r_req, timeout=timeout) as resp:
        raw_rules = resp.read()

    return import_rules_json(raw_rules, expected_sha256=expected_sha)
