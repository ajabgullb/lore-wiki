# Lore

**A knowledge wiki that maintains itself, and a knowledge graph you can read.**

Lore turns your raw documents into a web of linked markdown pages, written and kept up to date by a team of LLM agents. It then builds a graph from those pages, so it can answer questions that need several connected facts. Everything runs in your terminal, and the same engine will power a web interface later.

> **Status: early planning.** The design and the agent rulebook ([`AGENTS.md`](AGENTS.md)) are written. The code is not yet. Commands, tools and layout below describe the planned v0.1, and may change.

---

## Why Lore

Normal RAG searches raw text chunks every time you ask something, and the system never builds up knowledge. Lore does the opposite:

- **Work is done once, at ingest.** Reading and linking happens when a source is added, not at every question.
- **The wiki is the product.** You get plain markdown files under git that you can read, edit and browse in Obsidian.
- **Multi-hop questions work.** Pages carry typed links (`trained_on`, `improves_on`, ...). Lore follows those links to answer questions like "how does X relate to Y?".
- **Big-picture questions work too.** Lore clusters the graph into communities and writes a summary page for each one.
- **Nothing is made up.** Every claim must cite a source page, and a verifier agent checks claims before anything is committed.

Lore combines two ideas: Karpathy's *LLM Wiki* pattern (an LLM maintains a markdown wiki from raw sources) and *Graph RAG* (retrieval over entities and relations).

## How it works

```
raw sources ──► ingest crew ──► markdown wiki (git) ──► graph index
                                      ▲                     │
                                      └──── query agent ◄───┘
                                      (good answers are filed back as pages)
```

**Ingest.** A source goes through four specialist agents:
1. an *extractor* pulls out entities, relations and claims,
2. a *resolver* matches them to existing pages (or decides a new page is needed),
3. a *writer* creates and edits pages with minimal diffs,
4. a *verifier* checks every claim against the source and the page against the schema.

**Query.** The query agent decides whether a question is *local* or *global*:
- *Local:* hybrid search finds seed pages, the graph expands 1–2 hops (ranked with Personalized PageRank), and the agent reads whole pages.
- *Global:* the agent starts from community summary pages and drills into their members.

**Lint.** Graph algorithms find orphan pages, broken links, likely duplicates, suggested links, contradictions and uncited claims. Lint reports problems and only auto-fixes the safe ones.

## Architecture

Lore is a modular monolith. Agents never touch files or the graph directly. They call **MCP servers**, and each agent gets only the tools it needs.

![Lore architecture: interfaces, application API, LangGraph agent layer, three MCP servers, and storage](docs/architecture.svg)

| Layer | What it is |
|---|---|
| Interfaces | Terminal CLI (Typer) and TUI (Textual) first, web UI later on the same API |
| Application API | FastAPI plus an agent event stream |
| Agents | A LangGraph supervisor with extractor, resolver, writer, verifier, query and lint agents |
| MCP servers | `sources` (read-only), `wiki` (validated page edits), `graph` (hops, PageRank, communities) |
| Storage | Immutable raw store, git-backed markdown wiki, derived graph index (NetworkX, Postgres later) |

Because the wiki is exposed over MCP, outside agents such as Claude Code or Cursor can use it as well.

Two design rules keep the system trustworthy:
- **One writer.** Only the writer agent can edit pages, and ingests run one at a time.
- **The wiki is the source of truth.** The graph index is always derived from it and can be rebuilt at any time.

The full agent permissions, page formats, relation types and workflows are in [`AGENTS.md`](AGENTS.md).

## Planned usage

```bash
pip install lore-wiki

lore init my-wiki              # create a wiki with the default schema
lore ingest paper.pdf          # read a source and update the wiki
lore ask "How does HippoRAG differ from GraphRAG?"
lore lint                      # graph health report
lore tui                       # interactive view of agent steps and diffs
```

Models are set per agent role in a config file, not in code. The planned defaults are Opus for the supervisor, writer, verifier and query agents, Sonnet for the resolver and lint, and Haiku for the extractor. Ingest makes many calls, and extraction is simple, so cheap models there keep costs and wait times down.

## Repository layout (planned)

```
raw/            immutable source documents
wiki/           sources, entities, concepts, communities, answers
.wiki/          derived graph index and embeddings (rebuildable)
AGENTS.md       the schema and rules every agent follows
docs/           diagrams and design notes
src/lore_wiki/  application code
```

## Roadmap

- [ ] **1. Core and CLI:** ingest one source into pages and a graph, then ask questions (single agent)
- [ ] **2. MCP servers:** `sources`, `wiki` and `graph`, tested in MCP Inspector
- [ ] **3. Multi-agent crew:** supervisor and specialists, with the one-writer rule
- [ ] **4. Event stream and TUI**
- [ ] **5. Lint agent and community summaries**
- [ ] **6. Evaluation:** compare against plain vector RAG on multi-hop questions (HotpotQA or MuSiQue, plus a hand-written question set)
- [ ] **7. Web UI** on the same API

## Hard problems we expect

- **Entity resolution:** duplicate pages quietly break the graph, so Lore checks aliases, fuzzy matches and embeddings before creating any page.
- **Ingest cost:** one source can touch 10–15 pages, so ingests have a page budget.
- **Evaluation:** the claim "graph beats vector RAG" has to be shown on real questions, not assumed.

## Background and references

- Karpathy's *LLM Wiki* pattern (April 2026): an LLM-maintained markdown wiki with raw, wiki and schema layers.
- Edge et al., [*From Local to Global: A Graph RAG Approach to Query-Focused Summarization*](https://arxiv.org/abs/2404.16130)
- Gutiérrez et al., [*HippoRAG: Neurobiologically Inspired Long-Term Memory for LLMs*](https://arxiv.org/abs/2405.14831)
- Guo et al., [*LightRAG: Simple and Fast Retrieval-Augmented Generation*](https://arxiv.org/abs/2410.05779)
- Traag et al., [*From Louvain to Leiden: guaranteeing well-connected communities*](https://arxiv.org/abs/1810.08473)
- Trivedi et al., [*MuSiQue: Multihop Questions via Single-hop Question Composition*](https://arxiv.org/abs/2108.00573)
- Es et al., [*RAGAS: Automated Evaluation of Retrieval Augmented Generation*](https://arxiv.org/abs/2309.15217)
- Vannevar Bush, *As We May Think* (1945): the original "Memex", a machine that links documents with associative trails.

## Contributing

The project is at the design stage. The most useful contributions right now are feedback on the schema in [`AGENTS.md`](AGENTS.md) and on the relation types.

## License

Lore is released under the [MIT License](LICENSE).