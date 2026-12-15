from pathlib import Path

import pytest

from lore_wiki.core.models import Relation
from lore_wiki.core.parser import ParseError, load_page, load_wiki, parse_page

SAMPLE_WIKI = Path(__file__).resolve().parents[2] / "examples" / "sample-wiki" / "wiki"


def test_parses_frontmatter_fields():
    page = load_page(SAMPLE_WIKI / "entities" / "gpt-2.md")
    assert page.id == "gpt-2"
    assert page.type == "entity"
    assert page.kind == "model"
    assert page.title == "GPT-2"
    assert page.aliases == ["GPT2", "GPT-2 small"]
    assert page.sources == ["src-radford-2019"]
    assert page.status == "active"


def test_parses_typed_relations():
    page = load_page(SAMPLE_WIKI / "entities" / "gpt-2.md")
    assert page.relations == [
        Relation("is_a", "large-language-model"),
        Relation("uses", "transformer-decoder"),
        Relation("trained_on", "webtext"),
        Relation("introduced_in", "src-radford-2019"),
    ]


def test_plain_links_become_mentions_without_duplicates():
    page = load_page(SAMPLE_WIKI / "entities" / "gpt-2.md")
    # src-radford-2019 is linked twice in the body but listed once.
    assert page.mentions == ["src-radford-2019", "transformer-decoder"]


def test_relations_are_not_counted_as_mentions():
    page = load_page(SAMPLE_WIKI / "entities" / "gpt-2.md")
    assert "webtext" not in page.mentions  # only appears in the Relations section


def test_link_with_label_uses_the_target_id():
    text = "---\nid: a\ntype: entity\ntitle: A\n---\nSee [[b|the B page]] and [[c#intro]].\n"
    assert parse_page(text).mentions == ["b", "c"]


def test_windows_line_endings():
    text = "---\r\nid: a\r\ntype: concept\r\ntitle: A\r\n---\r\n## Relations\r\n- uses:: [[b]]\r\n"
    page = parse_page(text)
    assert page.id == "a"
    assert page.relations == [Relation("uses", "b")]


def test_missing_frontmatter_raises():
    with pytest.raises(ParseError, match="missing frontmatter"):
        parse_page("# Just a heading\n")


def test_missing_required_field_raises():
    with pytest.raises(ParseError, match="title"):
        parse_page("---\nid: a\ntype: entity\n---\nbody\n")


def test_load_wiki_reads_all_pages_by_id():
    pages = load_wiki(SAMPLE_WIKI)
    assert set(pages) == {"gpt-2", "transformer-decoder", "src-radford-2019"}


def test_duplicate_ids_raise(tmp_path):
    page = "---\nid: same\ntype: concept\ntitle: X\n---\n"
    (tmp_path / "one.md").write_text(page, encoding="utf-8")
    (tmp_path / "two.md").write_text(page, encoding="utf-8")
    with pytest.raises(ParseError, match="duplicate page id"):
        load_wiki(tmp_path)

