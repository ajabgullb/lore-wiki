from __future__ import annotations

import re
from pathlib import Path

import yaml

from .models import Page, Relation


class ParseError(ValueError):
    """Raised when a page file cannot be understood."""


# ---+ frontmatter +--- then the body. DOTALL lets "." match newlines.
_FRONTMATTER = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)(.*)\Z", re.DOTALL)
# [[target]] or [[target|label]] or [[target#heading]]; group 1 is the target id.
_WIKILINK = re.compile(r"\[\[([^\]|#]+?)(?:[|#][^\]]*)?\]\]")
# a whole line such as:  - uses:: [[transformer-decoder]]
_RELATION = re.compile(r"^\s*[-*]\s*([a-z_]+)::\s*\[\[([^\]|#]+?)(?:[|#][^\]]*)?\]\]\s*$")
_HEADING = re.compile(r"^##\s+(.*?)\s*$")

_REQUIRED = ("id", "type", "title")


def _as_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v) for v in value]
    return [str(value)]


def _split_relations(body: str) -> tuple[list[Relation], str]:
    """Pull typed relations out of the '## Relations' section.

    Returns the relations, plus the rest of the body (used to find plain links).
    """
    relations: list[Relation] = []
    rest: list[str] = []
    in_relations = False
    for line in body.splitlines():
        heading = _HEADING.match(line)
        if heading:
            in_relations = heading.group(1).strip().lower() == "relations"
        if in_relations:
            match = _RELATION.match(line)
            if match:
                relations.append(Relation(match.group(1), match.group(2).strip()))
            continue
        rest.append(line)
    return relations, "\n".join(rest)


def parse_page(text: str, path: Path | None = None) -> Page:
    """Turn the text of one markdown file into a Page."""
    where = str(path) if path else "<text>"
    text = text.replace("\r\n", "\n")  # Windows files often use CRLF line endings

    match = _FRONTMATTER.match(text)
    if not match:
        raise ParseError(f"{where}: missing frontmatter (--- block at the top)")

    try:
        meta = yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError as exc:
        raise ParseError(f"{where}: invalid YAML in frontmatter: {exc}") from exc
    if not isinstance(meta, dict):
        raise ParseError(f"{where}: frontmatter must be key: value pairs")

    missing = [key for key in _REQUIRED if key not in meta]
    if missing:
        raise ParseError(f"{where}: missing required field(s): {', '.join(missing)}")

    body = match.group(2)
    relations, rest = _split_relations(body)
    mentions = [m.strip() for m in _WIKILINK.findall(rest)]

    return Page(
        id=str(meta["id"]),
        type=str(meta["type"]),
        title=str(meta["title"]),
        kind=meta.get("kind"),
        aliases=_as_list(meta.get("aliases")),
        sources=_as_list(meta.get("sources")),
        status=str(meta.get("status", "active")),
        created=meta.get("created"),
        updated=meta.get("updated"),
        relations=relations,
        mentions=list(dict.fromkeys(mentions)),  # remove duplicates, keep order
        body=body,
        path=path,
    )


def load_page(path: Path) -> Page:
    return parse_page(path.read_text(encoding="utf-8"), path)


def load_wiki(wiki_dir: Path) -> dict[str, Page]:
    """Load every page under wiki_dir, keyed by page id."""
    pages: dict[str, Page] = {}
    for file in sorted(wiki_dir.rglob("*.md")):
        if file.name in {"index.md", "log.md"}:  # catalogue and log are not pages
            continue
        page = load_page(file)
        if page.id in pages:
            raise ParseError(f"duplicate page id '{page.id}': {file} and {pages[page.id].path}")
        pages[page.id] = page
    return pages

