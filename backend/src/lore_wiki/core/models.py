from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Relation:
    """A typed link from one page to another, e.g. uses:: [[transformer-decoder]]."""

    type: str  # relation name, e.g. "uses"
    target: str  # id of the page it points to, e.g. "transformer-decoder"


@dataclass
class Page:
    """One markdown page of the wiki, after parsing."""

    id: str
    type: str
    title: str
    kind: str | None = None
    aliases: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    status: str = "active"
    created: date | None = None
    updated: date | None = None
    relations: list[Relation] = field(default_factory=list)  # typed edges
    mentions: list[str] = field(default_factory=list)  # weak edges (plain [[links]])
    body: str = ""  # everything after the frontmatter, unchanged
    path: Path | None = None