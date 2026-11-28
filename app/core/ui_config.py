"""Centralized UI configuration and presentation helpers. No UI copy, limits, or labels are hardcoded in templates or JS."""
import re

from app.core import constants as c


def get_ui_config() -> dict:
    return {
        "site": {
            "name": "Lede Studio",
            "mode_label": "Guest mode",
            "base_url": "",
            "headline": "Write SEO articles. Four agents.",
            "subheadline": "Research, outline, draft, and review in one run. A Critic scores every article and sends it back once if it falls short.",
            "cta_label": "Continue as guest",
            "features": ["No sign-up", "Live agent progress", "Export MD, HTML, JSON"],
            "pipeline_title": "Pipeline",
            "start_eyebrow": "Start in a minute",
            "start_title": "Generate your first article",
            "start_cta_label": "Start",
            "trust_title": "Checked before you publish",
            "trust_text": "Keywords, readability, and facts audited against the brief.",
        },
        "routes": {
            "landing": "/",
            "dashboard": "/dashboard",
            "review": "/articles/{id}/review",
            "insights": "/articles/{id}/insights",
            "insights_index": "/insights",
        },
        "user": {
            "display_name": "Guest editor",
        },
        "landing": {
            "demo_progress": 2,
        },
        "limits": {
            "topic_min": c.TOPIC_MIN,
            "topic_max": c.TOPIC_MAX,
            "title_max": c.TITLE_MAX,
            "description_max": c.DESC_MAX,
            "pass_score": c.PASS_SCORE,
            "min_words": c.MIN_WORDS,
        },
        "placeholders": {
            "topic": "e.g. best laptops for students under 100000 PKR",
            "reference_urls": "https://example.com/source",
        },
        "defaults": {
            "audience": "University students",
            "tone": "friendly, practical",
            "mode": c.MODES[0],
        },
        "options": {
            "tones": [
                "friendly, practical",
                "authoritative, analytical",
                "conversational, engaging",
                "concise, technical",
            ],
            "modes": [
                {"value": "english", "label": "English"},
                {"value": "bilingual", "label": "English + Roman Urdu"},
            ],
        },
        "agents": [
            {
                "id": "researcher",
                "name": "Researcher",
                "description": "Brief and intent",
                "step_label": c.LABELS["researcher"],
                "active_description": "Gathering search intent and verified facts",
                "running_detail": "Researcher is gathering intent and facts.",
            },
            {
                "id": "outliner",
                "name": "Outliner",
                "description": "SEO outline",
                "step_label": c.LABELS["outliner"],
                "active_description": "Building headings and SEO metadata",
                "running_detail": "Outliner is building headings and SEO metadata.",
            },
            {
                "id": "writer",
                "name": "Writer",
                "description": "Long-form draft",
                "step_label": c.LABELS["writer"],
                "active_description": "Writing long-form SEO sections",
                "running_detail": "Writer is drafting sections and FAQs.",
            },
            {
                "id": "critic",
                "name": "Critic",
                "description": "Score and revise",
                "step_label": c.LABELS["critic"],
                "active_description": "Auditing rubric and SEO checks",
                "running_detail": "Critic is auditing SEO checks and rubric.",
            },
        ],
        "agent_run_labels": {
            "researcher": "Researcher",
            "outliner": "Outliner",
            "writer": "Writer",
            "critic": "Critic",
            "writer_revision": "Writer revision",
            "critic_reaudit": "Critic re-audit",
        },
        "progress": {
            "idle_message": "Waiting for a topic.",
            "starting_message": "Starting the editorial pipeline...",
            "revision_message": "Critic requested one revision pass.",
            "done_message": "Draft ready. Opening review...",
            "error": "Pipeline could not complete. Please try again.",
            "retry_label": "Try again",
        },
        "steps": [
            {"id": "draft", "label": "Draft", "done_label": "Draft"},
            {"id": "approved", "label": "Approved", "done_label": "Approved"},
            {"id": "published", "label": "Publish", "done_label": "Published"},
        ],
        "status_labels": {s: s.title() for s in c.STATUSES},
        "messages": {
            "status": {
                "draft": "Read the article, then edit or approve it.",
                "edit": "Editing: click any paragraph and type. Approve saves your changes.",
                "approved": "Approved. Publish to unlock the exports.",
                "published": "Published. Your exports are ready.",
            },
            "empty": {
                "article": "No article content is available yet.",
                "rubric": "No rubric scores recorded yet.",
                "feedback": "No critic feedback items.",
                "agent_runs": "No agent latency records yet.",
                "seo": "No SEO metadata recorded yet.",
                "brief": "No research brief recorded yet.",
                "stats": "No published articles yet.",
                "no_articles": "Generate an article first to view pipeline insights.",
            },
            "loading": "Loading...",
            "error": "Unable to load data.",
        },
        "actions": {
            "draft": [
                {"id": "edit", "label": "Edit", "icon": "edit", "variant": "primary"},
                {"id": "approved", "label": "Approve", "icon": "check", "variant": "secondary", "next_status": "approved"},
            ],
            "edit": [
                {"id": "cancel", "label": "Cancel", "icon": "close", "variant": "primary"},
                {"id": "approved", "label": "Approve", "icon": "check", "variant": "secondary", "next_status": "approved"},
            ],
            "approved": [
                {"id": "publish", "label": "Publish", "icon": "check", "variant": "primary", "next_status": "published"},
            ],
            "published": [],
            "new_brief": "/dashboard",
        },
        "exports": [
            {"format": fmt, "label": fmt.upper(), "icon": "download"} for fmt in c.EXPORT_FORMATS
        ],
        "rubric": [
            {"key": "keyword_placement", "label": "Keyword placement", "color": "blue"},
            {"key": "readability", "label": "Readability", "color": "yellow"},
            {"key": "factual_consistency", "label": "Factual consistency", "color": "green"},
            {"key": "fluff", "label": "Zero fluff", "color": "orange"},
        ],
        "toasts": {
            "published": "Published",
            "approved": "Approved",
            "saved": "Saved",
            "link_copied": "Link copied",
            "error": "Could not update article",
        },
        "nav": [
            {"id": "home", "icon": "home", "label": "Home", "href": "/"},
            {"id": "new_brief", "icon": "plus", "label": "New brief", "href": "/dashboard"},
            {"id": "insights", "icon": "bars", "label": "Pipeline insights"},
        ],
        "pages": {
            "new_brief": {
                "greeting": "Hello there!",
                "title": "New brief",
                "subtitle": "Enter a topic and configure the editorial pipeline.",
                "brief_title": "Brief",
                "run_title": "Run the pipeline",
                "run_hint": "Four agents run in order and hand off to review.",
                "generate_label": "Generate article",
                "running_label": "Generating...",
                "progress_title": "Agent progress",
                "labels": {
                    "topic": "Topic or keyword",
                    "audience": "Audience",
                    "tone": "Tone",
                    "mode": "Language mode",
                    "reference_urls": "Add reference URLs (optional)",
                    "bilingual_summary": "Roman Urdu summary",
                    "now": "Now",
                },
            },
            "review": {
                "greeting": "Hello there!",
                "rubric_title": "Rubric",
                "article_title": "Article",
                "read_only_label": "Read only",
                "editing_label": "Editing",
                "live_now_label": "Live now",
                "published_prefix": "Published",
                "link_prefix": "Link",
                "copy_link_label": "Copy link",
                "new_brief_label": "New brief",
                "bilingual_label": "Roman Urdu summary",
                "see_more_label": "See more",
                "see_less_label": "See less",
            },
            "insights": {
                "greeting": "Hello there!",
                "title": "Pipeline insights",
                "subtitle": "Everything about how this article was made.",
                "rubric_title": "Rubric",
                "feedback_title": "Critic feedback",
                "latency_title": "Agent latency",
                "seo_title": "SEO metadata",
                "brief_title": "Research brief",
                "meta_title_label": "Meta title",
                "meta_description_label": "Meta description",
                "stats": [
                    {"key": "quality_score", "label": "Critic score", "color": "blue"},
                    {"key": "word_count", "label": "words", "color": "orange"},
                    {"key": "search_intent", "label": "search intent", "color": "yellow"},
                    {"key": "pipeline_ms", "label": "pipeline time", "color": "green"},
                ],
            },
        },
    }


def build_slug_url(article: dict, base_url: str = "") -> str:
    source = article.get("meta_title") or article.get("topic") or f"article-{article.get('id', '')}"
    slug = re.sub(r"[^a-z0-9]+", "-", str(source).lower()).strip("-")[:80] or "article"
    prefix = base_url.rstrip("/")
    return f"{prefix}/{slug}"


def compute_steps(status: str, cfg: dict | None = None) -> list[dict]:
    ui = cfg or get_ui_config()
    order = {s["id"]: idx for idx, s in enumerate(ui["steps"])}
    cur = order.get(status, 0)
    result = []
    for idx, step in enumerate(ui["steps"]):
        if status == "published" or idx < cur or (status == "approved" and idx == cur):
            state = "done"
        elif idx == cur or (status == "approved" and step["id"] == "published"):
            state = "current"
        else:
            state = "pending"
        label = step["done_label"] if state == "done" else step["label"]
        result.append({"id": step["id"], "label": label, "state": state})
    return result


def build_rubric_rows(report: dict | None, cfg: dict | None = None) -> list[dict]:
    if not report:
        return []
    ui = cfg or get_ui_config()
    rows = []
    for item in ui["rubric"]:
        val = report.get(item["key"])
        if val is not None:
            rows.append({"key": item["key"], "label": item["label"], "value": val, "color": item["color"]})
    return rows


def enrich_article(article: dict, cfg: dict | None = None) -> dict:
    """Attach computed view fields (slug_url, published_at, word_count, pipeline_ms) without mutating DB fields."""
    ui = cfg or get_ui_config()
    md = article.get("content_markdown") or ""
    runs = article.get("agent_runs") or []
    published_at = article.get("published_at") or (
        article.get("updated_at") if article.get("status") == "published" else None
    )
    return {
        **article,
        "slug_url": article.get("slug_url") or build_slug_url(article, ui["site"]["base_url"]),
        "published_at": published_at,
        "word_count": len(md.split()) if md.strip() else 0,
        "pipeline_ms": sum((r.get("latency_ms") or 0) for r in runs),
    }
