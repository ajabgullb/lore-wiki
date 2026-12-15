# AGENTS.md: Lore

> Schema version: **0.1.1** · Last updated: 2026-12-04 · Package: `lore-wiki` · Import: `lore_wiki` · CLI: `lore`
>
> This file is the operating manual for every agent that reads or writes this wiki: the project's own LangGraph agents, Claude Code, Codex, Cursor, or any other MCP client. Read it fully before doing anything. If an instruction elsewhere conflicts with this file, this file wins.

## 1. What this project is

The project is an LLM-maintained knowledge wiki that also acts as a knowledge graph.

- **Raw sources** (papers, articles, notes) go in.
- Agents turn them into **linked markdown pages**, one page per entity, concept or source. Each page has typed links to other pages.
- A **graph index** is built from those links and used for multi-hop retrieval (Graph RAG).
- People read and edit the wiki directly (for example in Obsidian). The graph is always derived from the wiki, never the other way round.

**Source of truth:** `raw/` holds the facts, `wiki/` holds the knowledge, and `.wiki/` is disposable derived data.

## 2. Ground rules (non-negotiable)

1. **`raw/` is read-only.** Never edit, rename or delete a raw source.
2. **Every claim needs a citation.** A factual statement without a link to a source page must not be written.
3. **Only the writer edits `wiki/`.** All other agents read, propose or report.
4. **One ingest at a time.** Never edit a page while another job holds its lock.
5. **Use only the relation types in §5.** If a relationship doesn't fit any of them, use a plain link or flag it. Do not invent new relation types.
6. **Never delete pages.** Set `status: deprecated` and add a `superseded_by::` relation instead.
7. **Do not fill gaps from model knowledge.** If the sources don't say it, the wiki doesn't say it. Put unknowns under *Open questions*.
8. **Edit minimally.** Change only the lines you need to. Never rewrite a whole page to add one fact.
9. **Never hand-edit `.wiki/`.** It is rebuilt automatically.

## 3. Repository layout

```
raw/                    # immutable source documents (read-only)
wiki/
  sources/              # one summary page per raw source      (type: source)
  entities/             # people, orgs, models, datasets, tools (type: entity)
  concepts/             # ideas, methods, techniques            (type: concept)
  communities/          # generated cluster summaries           (type: community)
  answers/              # filed-back answers to good questions  (type: answer)
  index.md              # human-readable catalogue of all pages
  log.md                # append-only log of every operation
.wiki/                  # DERIVED: graph index, embeddings, hashes (never edit)
AGENTS.md               # this file
CLAUDE.md               # contains "@AGENTS.md" so Claude Code loads this file
```

## 4. Pages

### 4.1 Page types

| Type | Folder | One page per… | Required sections |
|---|---|---|---|
| `source` | `sources/` | raw document | Summary, Key claims, Entities mentioned |
| `entity` | `entities/` | concrete thing (see `kind`) | Summary, Relations, Key facts |
| `concept` | `concepts/` | idea / method / technique | Summary, Relations, Explanation |
| `community` | `communities/` | graph cluster (generated) | Theme, Members, Summary |
| `answer` | `answers/` | reusable answered question | Question, Answer, Pages used |

Entity `kind` values: `person`, `organization`, `model`, `dataset`, `benchmark`, `tool`, `paper-venue`.

### 4.2 IDs and filenames

- The filename is the canonical ID: lowercase kebab-case, for example `gpt-2.md` or `leiden-algorithm.md`.
- Source pages start with `src-` followed by author and year, for example `src-radford-2019.md`.
- Community pages start with `com-` and answer pages start with `ans-`.
- When two things share a name, add a qualifier: `transformer-architecture` vs `transformers-library`.

### 4.3 Frontmatter (required on every page)

```yaml
---
id: gpt-2                       # must equal the filename stem
type: entity                    # source | entity | concept | community | answer
kind: model                     # entities only
title: GPT-2
aliases: [GPT2, GPT-2 small]    # every other name it goes by; used for entity resolution
sources: [src-radford-2019]     # every source page this page cites
status: active                  # active | stub | deprecated
created: 2026-12-04
updated: 2026-12-04
---
```

### 4.4 Links and citations

- **Typed edges** go only in the `## Relations` section and use the form `relation:: [[target-id]]`. The graph parser reads only these as typed edges.
- **Plain links** `[[target-id]]` anywhere else become weak `mentions` edges.
- **Citations:** each claim ends with a link to its source page, for example `... has 1.5B parameters. [[src-radford-2019]]`.
- Never write inverse edges by hand (for example `used_by`). The graph index computes them.

### 4.5 Example entity page

```markdown
---
id: gpt-2
type: entity
kind: model
title: GPT-2
aliases: [GPT2, GPT-2 small]
sources: [src-radford-2019]
status: active
created: 2026-12-04
updated: 2026-12-04
---
# GPT-2

## Summary
A decoder-only transformer language model released by OpenAI in 2019. [[src-radford-2019]]

## Relations
- is_a:: [[large-language-model]]
- uses:: [[transformer-decoder]]
- trained_on:: [[webtext]]
- created_by:: [[openai]]
- introduced_in:: [[src-radford-2019]]

## Key facts
- The largest version has 1.5B parameters. [[src-radford-2019]]

## Open questions
- None yet.
```

## 5. Relation types (closed set)

| Relation | Meaning | Typical from → to |
|---|---|---|
| `is_a` | X is a kind of Y | any → concept |
| `part_of` | X is a component of Y | any → any |
| `uses` | X uses or depends on Y | model/tool/concept → any |
| `introduced_in` | X was first described in Y | any → source |
| `created_by` | X was made by Y | model/dataset/tool → person/org |
| `trained_on` | X was trained on Y | model → dataset |
| `evaluated_on` | X was evaluated on Y | model/method → benchmark/dataset |
| `improves_on` | X claims to beat or extend Y | model/method → model/method |
| `alternative_to` | X and Y solve the same problem differently | any → any |
| `contradicts` | sources disagree about X vs Y (explain in *Open questions*) | any → any |
| `superseded_by` | X is deprecated in favour of Y | any → any |

To add a relation type, a human must approve it. Then update this table, bump the schema version and add an entry to `log.md`.

## 6. Entity resolution (before creating any page)

Duplicate pages quietly break the graph, so check before creating anything:

1. **Normalize** the name: lowercase, strip punctuation, expand known abbreviations.
2. **Exact match** against every page's `id`, `title` and `aliases`.
3. **Fuzzy match** on names, then **embedding similarity** on summaries. Use the thresholds in config.
4. **If the result is ambiguous**, the resolver decides between `MERGE <id>` and `NEW`, with a one-line reason that goes into the log.
5. **Prefer merging.** When you merge, add the new name to `aliases`.
6. **If still unsure**, create the page with `status: stub` and add it to the ingest report for human review.

## 7. Workflows

### 7.1 Ingest (`lore ingest <file>`)

| Step | Agent | Output |
|---|---|---|
| 1. Register the job and take the lock | supervisor | job id |
| 2. Read the source and extract entities, relations and claims as JSON | extractor | extraction JSON (validated against the schema) |
| 3. Map each entity to an existing ID or `NEW` | resolver | resolution map |
| 4. Write the source page, then create or update the affected pages with minimal diffs | writer | page diffs |
| 5. Check every new claim against the source, then check frontmatter, IDs and relation types | verifier | pass, or a list of failures |
| 6. On failure, the writer fixes and resubmits (at most 2 rounds), otherwise the job is flagged | writer / supervisor | ready to commit |
| 7. Commit: rebuild the graph for changed pages, update `index.md`, append to `log.md` and make a git commit | supervisor | commit |

- **Budget:** one ingest may touch at most **15 pages**. If it needs more, stop and report instead of continuing.
- **Commit message:** `ingest: <source-id> (+<created> ~<updated>)`.

### 7.2 Query (`lore ask "<question>"`)

1. **Classify** the question as *local* (about specific things and how they connect) or *global* (themes across the whole wiki).
2. **Local questions:**
   - Find seed pages with hybrid search.
   - Expand 1–2 hops, ranked with Personalized PageRank.
   - Read **whole pages**, not chunks, within the context budget.
3. **Global questions:** start from the `communities/` pages, then go into their member pages as needed.
4. **Answer with citations** to wiki pages, and to their source pages for key facts.
5. **If the wiki doesn't contain the answer, say so.** Any outside knowledge must be clearly labelled as not from the wiki.
6. **File back:** if the answer is substantial and reusable, propose an `answers/ans-<slug>.md` page. The writer creates it.

### 7.3 Lint (`lore lint`)

Lint **reports**. It edits nothing, except the safe automatic fixes marked ✅.

| Check | How it's found | Action |
|---|---|---|
| Orphan pages | nodes with no edges | report |
| Broken links | links to IDs that don't exist | ✅ fix if the ID matches an alias, otherwise report |
| Likely duplicates | high embedding similarity plus shared neighbours | report as merge candidates |
| Suggested links | common neighbours / Adamic-Adar | report |
| Contradictions | `contradicts` edges, or conflicting claims on the same pair | report |
| Uncited claims | claim lines without a `[[src-…]]` link | report |
| Schema violations | bad frontmatter, unknown type or relation, ID ≠ filename | report |
| Stale stubs | `status: stub` for more than 14 days | report |

Lint writes its report to stdout or the event stream, and adds a summary line to `log.md`.

## 8. Agents and permissions

Each agent gets **only** the MCP tools listed for it. The model tier is a default and can be overridden in config.

| Agent | Job | MCP tools | Default model |
|---|---|---|---|
| supervisor | routing, locks, commits | job / lock tools | opus |
| extractor | entities, relations and claims from a source | `sources.*` | haiku |
| resolver | match entities to existing pages | `wiki.search_pages`, `wiki.read_page`, `graph.find_similar` | sonnet |
| writer | create and edit pages | `wiki.*` (only agent with write access) | opus |
| verifier | check claims and schema | `sources.read_source`, `wiki.read_page`, `wiki.validate_page` | opus |
| query | answer questions | `wiki.search_pages`, `wiki.read_page`, `graph.*` (read) | opus |
| lint | graph health checks | `wiki.read_page`, `wiki.list_pages`, `graph.*` (read) | sonnet |

## 9. MCP tool contract (planned interface)

| Server | Tool | Purpose |
|---|---|---|
| `sources` (read-only) | `list_sources()` | list raw documents |
| | `read_source(source_id, start?, end?)` | read a document or a range of it |
| `wiki` | `search_pages(query, k)` | hybrid BM25 + vector search |
| | `read_page(id)` / `list_pages(type?)` | read pages |
| | `validate_page(content)` | check a page against this schema |
| | `create_page(id, content)` / `edit_page(id, diff)` | **writer only**; validates before saving |
| `graph` (read) | `neighbors(id, relation?, depth?)` | k-hop expansion |
| | `personalized_pagerank(seeds, k)` | rank related pages |
| | `shortest_path(a, b)` | how two pages connect |
| | `communities(level?)` | Leiden clusters |
| | `find_similar(id, k)` | duplicate and link candidates |

## 10. Writing style

- Neutral and factual, with **one claim per bullet**.
- Use absolute dates ("in 2019"), never relative ones ("recently").
- Spell out an acronym the first time it appears on a page.
- Keep pages under about 800 words. Split larger topics into sub-pages linked with `part_of::`.
- Use the wiki's own vocabulary. Check `aliases` before introducing a new term.

## 11. `log.md` format

Append only. Never edit past entries.

```
## [2026-12-04 17:30] ingest | src-radford-2019 | +3 created ~5 updated | ok
## [2026-12-04 18:02] lint   | 2 orphans, 1 duplicate candidate        | report
## [2026-12-04 18:10] query  | filed ans-gpt2-vs-bert                  | ok
```

## 12. Changing this file

A human must approve any change to page types, relation types, folder layout or agent permissions. Bump the schema version at the top and log the change. Agents may *propose* schema changes in their reports but must never apply them.