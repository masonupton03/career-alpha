"""Loads config/employers.toml into validated Source objects."""

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "employers.toml"
ID_PATTERN = re.compile(r"^[a-z0-9_-]+$")
ACCESS_LEVELS = {"documented_api", "unresolved", "restricted"}


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Source:
    id: str
    employer: str
    ats: str
    enabled: bool
    access: str
    method: str
    endpoint: str
    pagination: str
    url_template: str
    params: dict
    pace_seconds: float
    timeout_seconds: float
    max_retries: int
    max_retry_after: float
    max_passes: int
    max_postings: int
    large_drop_ratio: float
    large_drop_floor: int
    empty_confirm_floor: int
    confirm_attempts: int
    confirm_delay_seconds: float
    supplements: dict | None = None
    page_size: int | None = None
    total_cap: int | None = None
    search_term: str | None = None
    category: str | None = None
    priority: int | None = None
    substitute: bool = False
    approval: str | None = None
    disabled_reason: str | None = None


@dataclass(frozen=True)
class Config:
    sources: tuple
    min_configured_sources: int = 0

    @property
    def enabled(self):
        return tuple(s for s in self.sources if s.enabled)

    def get(self, source_id):
        for source in self.sources:
            if source.id == source_id:
                return source
        raise ConfigError(f"unknown source: {source_id}")


def build_source(raw, defaults, ats_defaults):
    from .adapters import ADAPTERS

    ats = raw.get("ats")
    if ats not in ADAPTERS:
        raise ConfigError(f"{raw.get('id')}: unsupported ats {ats!r}")
    merged = {**defaults, **ats_defaults.get(ats, {}), **raw}
    try:
        source = Source(**merged)
    except TypeError as exc:
        raise ConfigError(f"{raw.get('id')}: {exc}") from exc

    if not ID_PATTERN.match(source.id):
        raise ConfigError(f"invalid source id: {source.id!r}")
    if source.access not in ACCESS_LEVELS:
        raise ConfigError(f"{source.id}: unknown access level {source.access!r}")
    if source.enabled and source.access != "documented_api" and not source.approval:
        raise ConfigError(f"{source.id}: enabling an {source.access} source requires an `approval` note")
    if source.method not in ("GET", "POST"):
        raise ConfigError(f"{source.id}: method must be GET or POST")
    if source.pagination not in ("none", "offset"):
        raise ConfigError(f"{source.id}: pagination must be 'none' or 'offset'")
    if source.pagination == "offset" and not source.page_size:
        raise ConfigError(f"{source.id}: offset pagination requires page_size")
    return source


def load_config(path=DEFAULT_CONFIG):
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    sources = tuple(build_source(raw, data.get("defaults", {}), data.get("ats", {}))
                    for raw in data.get("sources", []))
    ids = [s.id for s in sources]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        raise ConfigError(f"duplicate source ids: {duplicates}")
    config = Config(sources, data.get("pipeline", {}).get("min_configured_sources", 0))
    if len(config.enabled) < config.min_configured_sources:
        raise ConfigError(f"{len(config.enabled)} sources enabled; at least "
                          f"{config.min_configured_sources} are required")
    return config
