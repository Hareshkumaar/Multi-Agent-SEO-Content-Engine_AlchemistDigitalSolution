# Lede Studio: Multi-Agent SEO Content Engine

Four specialised AI agents research, outline, write, and critique an article in a single guest-mode studio. A Critic score below `80` sends the draft back to the Writer once for revision. A human editor reviews, edits in place, approves, publishes, and exports as Markdown, HTML (with FAQ JSON-LD schema), or JSON.

**Live app:** https://multi-agent-seo-content-engine-alch.vercel.app (first load after idle can be slow due to cold start)

## Architecture

```mermaid
flowchart LR
  A[Brief form: topic, audience, tone, mode, URLs] --> B[1 Researcher]
  B -->|ResearchBrief| C[2 Outliner]
  C -->|Outline + meta + FAQs| D[3 Writer]
  D -->|Markdown draft| E[4 Critic]
  E -->|score >= 80| F[Save draft in Supabase]
  E -->|score < 80, first pass only| D
  F --> G[Review, edit in place, approve, publish, export]
```

| Agent | Input | Output (Pydantic model) |
|---|---|---|
| Researcher | topic, audience, tone, mode, optional reference URLs | `ResearchBrief`: intent, keywords, angles, facts |
| Outliner | research brief | `Outline`: H1/H2/H3, meta title (`60` max), meta description (`155` max), FAQs |
| Writer | brief, outline, tone, mode, Critic feedback on revision | `Draft`: 1,000–1,300+ word Markdown, Roman Urdu summary in bilingual mode |
| Critic | draft, brief, outline headings, deterministic SEO checks | `CriticReport`: 4 rubric scores (`keyword_placement`, `readability`, `factual_consistency`, `fluff`) plus actionable feedback |

**Trust rule:** the LLM judges editorial quality; Python computes everything deterministic (word count, primary keyword in H1 and first 100 words, meta title/description lengths). If a hard check fails, the final score is capped at `79`, which triggers one automatic revision. Every agent output is validated with Pydantic (up to 2 retries with validation errors appended), and every step logs tokens and latency to `agent_runs`.

**Provider resilience:** `app/llm/client.py` calls the configured primary provider (`LLM_PROVIDER=groq` by default) and automatically shifts to Gemini (`gemini-3-flash-preview` with minimal thinking and multi-model fallback) on rate limits (`429`) or provider errors when both keys are configured.

## Setup

1. Create a Supabase project and run `sql/schema.sql` in the SQL editor:

```sql
create table if not exists articles (
  id bigint generated always as identity primary key,
  topic text not null,
  target_keyword text,
  search_intent text check (search_intent in ('Informational','Commercial','News Analysis')),
  meta_title text check (char_length(meta_title) <= 60),
  meta_description text check (char_length(meta_description) <= 155),
  outline_json jsonb,
  content_markdown text,
  bilingual_summary text,
  quality_score int check (quality_score between 0 and 100),
  status text not null default 'draft' check (status in ('draft','approved','published')),
  published_at timestamptz,
  created_at timestamptz not null default now(),
  audience text,
  tone text,
  mode text default 'english',
  research_brief_json jsonb,
  critic_report_json jsonb,
  updated_at timestamptz not null default now()
);

create table if not exists agent_runs (
  id bigint generated always as identity primary key,
  article_id bigint not null references articles(id) on delete cascade,
  agent_name text not null check (agent_name in
    ('researcher','outliner','writer','critic','writer_revision','critic_reaudit')),
  input_tokens int,
  output_tokens int,
  latency_ms int,
  critic_feedback_json jsonb,
  created_at timestamptz not null default now()
);

create index if not exists agent_runs_article_idx on agent_runs (article_id);
create index if not exists articles_status_idx on articles (status, created_at desc);
```

2. Copy `.env.example` to `.env` and fill in your keys (`GROQ_API_KEY`, optional `GEMINI_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`). Never commit `.env`.
3. Run locally:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

4. Open `http://localhost:8000`, click **Continue as guest**, and enter a topic.
5. Run tests (no API keys needed): `python -m pytest -q`
6. Smoke run against a running server: `python scripts/smoke.py http://localhost:8000 "your topic"`

## Deploy on Vercel

Push to GitHub, import the repo in Vercel (FastAPI entrypoint via `main.py` and `vercel.json`), and set the `.env.example` variables under **Project Settings → Environment Variables**. Static assets live in `public/`, and all persistence goes through Supabase.

## API & Web Routes

| Method and path | Purpose |
|---|---|
| `POST /api/generate` | Body: `topic`, `audience`, `tone`, `mode`, `reference_urls`. Streams SSE progress events (`article_id`, `node`, `next`, `detail`, `score`) |
| `GET /api/config` | Centralized dynamic UI configuration, limits, options, labels, and action maps |
| `GET /api/stats` | Average `quality_score` across generated articles for the landing ring |
| `GET /api/articles` | List articles, optional `?status=` |
| `GET /api/articles/{id}` | Article plus `agent_runs` and computed `slug_url`, `word_count`, `pipeline_ms`, `published_at` |
| `PATCH /api/articles/{id}/status` | Enforced transitions: `draft` → `approved` → `published` |
| `PUT /api/articles/{id}` | Save in-place Markdown and meta edits |
| `GET /api/articles/{id}/export?format=md\|html\|json` | Download a published article |
| `GET /health` | Health check |
| `GET /`, `/dashboard`, `/articles/{id}/review`, `/articles/{id}/edit`, `/articles/{id}/insights`, `/insights`, `/{slug}` | Guest-mode bento UI and public published article route |

## Project layout

```
main.py                 Vercel / ASGI entry
public/                 css/tokens.css + js/ (api.js, landing.js, progress.js, editor.js, insights.js)
docs/screenshots/       Current UI screenshots (Landing, Review Draft/Approved/Published, Pipeline Insights)
sql/schema.sql          Supabase schema
app/core/               config.py (env), constants.py (limits/domains), ui_config.py (dynamic UI config)
app/llm/                client.py (primary + fallback), validated.py, providers/ (groq.py, gemini.py)
app/agents/             base.py, 4 agents, prompts/*.md
app/schemas/            Pydantic models
app/pipeline/           state, routing, LangGraph graph
app/checks/             seo.py (deterministic checks), scoring.py (cap rule)
app/db/                 Supabase client and repositories
app/services/           export, SSE stream, reference URL fetch
app/api/ and app/web/   thin routes, Jinja templates, and reusable component macros
tests/                  schema, checks, router, status, fallback, config/stats, pages, and pipeline loop tests
```

## Screenshots

| Screen | Preview |
|---|---|
| Landing (Guest Entry) | ![Landing](docs/screenshots/01-landing.png) |
| Review (Draft) | ![Review Draft](docs/screenshots/02-review-draft.jpg) |
| Review (Approved) | ![Review Approved](docs/screenshots/03-review-approved.jpg) |
| Review (Published) | ![Review Published](docs/screenshots/04-review-published.jpg) |
| Pipeline Insights | ![Pipeline Insights](docs/screenshots/05-pipeline-insights.png) |

## Sample output

Observed from a real run (`how to screen record on laptop`, total pipeline time `18.1s`, `1,210` words):

| Field | Value |
|---|---|
| Topic | how to screen record on laptop |
| Intent | Informational |
| Meta title | How to screen record on laptop - Free step-by-step guide (`56 / 60`) |
| Meta description | Learn how to screen record on laptop quickly with built-in tools and free software, plus tips for audio, resolution, and file size for your assignments. (`152 / 155`) |
| Final Critic score | `95` |

| Agent run | Latency |
|---|---|
| Researcher | `2.7s` |
| Outliner | `5.3s` |
| Writer | `5.4s` |
| Critic | `4.7s` |

## Limitations and future work

- Reference URL fetching uses basic text extraction; a production fetcher would block private network ranges.
- Guest mode has no user accounts, so anyone with a workspace link can edit or publish drafts.
- Possible additions: an articles archive/search view and multi-run analytics across `agent_runs`.
