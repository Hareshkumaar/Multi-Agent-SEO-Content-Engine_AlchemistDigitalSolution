"""Quick checks: schemas, SEO checks, router, status transitions, page rendering."""
import pytest
from fastapi.testclient import TestClient
from langgraph.graph import END
from pydantic import ValidationError

from app.checks.scoring import final_score, hard_failures
from app.checks.seo import run_checks
from app.db.repositories.agent_runs import agent_runs
from app.db.repositories.articles import articles
from app.main import app
from app.pipeline.routing import route_after_critic
from app.schemas.critic import CriticReport
from app.schemas.outline import Outline
from app.schemas.research import ResearchBrief

client = TestClient(app)
BRIEF = dict(search_intent="informational", intent_reason="x", primary_keyword="seo tips",
             secondary_keywords=["a", "b", "c"], key_angles=["1", "2", "3", "4"],
             facts=[{"statement": "f", "source": "general_knowledge"}] * 5, audience_notes="n")


def test_schemas_enforce_limits():
    assert ResearchBrief(**BRIEF).search_intent == "Informational"          # label is normalised
    with pytest.raises(ValidationError):
        ResearchBrief(**{**BRIEF, "search_intent": "Navigational"})
    sections = [{"h2": "x"}] * 4
    with pytest.raises(ValidationError):
        Outline(h1="h", sections=sections, meta_title="t" * 61, meta_description="d", faqs=["q"] * 3)


def test_keyword_checks_and_cap():
    outline = {"meta_title": "short", "meta_description": "short"}
    c = run_checks("# SEO Tips\n" + "word " * 20, "seo tips", outline)
    assert c["kw_in_h1"] and c["kw_in_first_100"] and c["word_count"] < 1000
    fails = hard_failures(c)
    assert len(fails) == 1 and "words" in fails[0]["issue"]
    report = CriticReport(keyword_placement=95, readability=95, factual_consistency=95, fluff=95, feedback=[])
    assert final_score(report, fails) == 79 and final_score(report, []) == 95


def test_router():
    assert route_after_critic({"score": 70, "revisions": 0}) == "writer"
    assert route_after_critic({"score": 70, "revisions": 1}) == END
    assert route_after_critic({"score": 85, "revisions": 0}) == END


def test_status_transitions(monkeypatch):
    state = {"id": 1, "status": "draft", "topic": "seo tips", "meta_title": "SEO Tips"}
    monkeypatch.setattr(articles, "get", lambda i: dict(state))
    monkeypatch.setattr(articles, "update", lambda i, f: state.update(f) or dict(state))

    assert client.patch("/api/articles/1/status", json={"status": "published"}).status_code == 400
    assert client.get("/api/articles/1/export?format=md").status_code == 400

    res_app = client.patch("/api/articles/1/status", json={"status": "approved"})
    assert res_app.status_code == 200 and res_app.json()["status"] == "approved"
    assert client.get("/api/articles/1/export?format=md").status_code == 400

    res_pub = client.patch("/api/articles/1/status", json={"status": "published"})
    assert res_pub.status_code == 200 and res_pub.json()["status"] == "published"
    assert res_pub.json()["slug_url"] == "/seo-tips"
    assert res_pub.json()["published_at"] is not None

    assert client.patch("/api/articles/1/status", json={"status": "approved"}).status_code == 400


def test_config_and_stats(monkeypatch):
    monkeypatch.setattr(
        articles,
        "select",
        lambda *a, **k: [{"quality_score": 80}, {"quality_score": 92}, {"quality_score": None}],
    )
    cfg = client.get("/api/config")
    assert cfg.status_code == 200
    data = cfg.json()
    assert data["limits"]["title_max"] == 60
    assert data["limits"]["description_max"] == 155
    assert data["limits"]["pass_score"] == 80
    assert len(data["agents"]) == 4

    stats = client.get("/api/stats")
    assert stats.status_code == 200
    assert stats.json() == {"average_score": 86, "total_articles": 3}


def test_pages_render(monkeypatch):
    sample = {
        "id": 1,
        "topic": "seo tips",
        "status": "published",
        "mode": "bilingual",
        "search_intent": "Informational",
        "quality_score": 86,
        "content_markdown": "# SEO Tips\n\n## FAQ\n### Why?\nBecause.",
        "bilingual_summary": "Mukhtasar khulasa.",
        "meta_title": "SEO Tips Guide",
        "meta_description": "Learn practical SEO tips.",
        "outline_json": {"faqs": ["Why?"]},
        "research_brief_json": {
            "intent_reason": "Users want practical SEO tips.",
            "secondary_keywords": ["seo checklist", "on-page seo", "keyword research"],
        },
        "critic_report_json": {
            "keyword_placement": 78,
            "readability": 88,
            "factual_consistency": 95,
            "fluff": 85,
            "feedback": [{"issue": "Add more examples", "fix": "Include two local examples", "severity": "medium"}],
        },
        "published_at": "2026-11-28T11:55:00+00:00",
    }
    monkeypatch.setattr(articles, "get", lambda i: dict(sample))
    monkeypatch.setattr(articles, "select", lambda *a, **k: [{"id": 1, "created_at": "2026-11-28T10:00:00Z"}])
    monkeypatch.setattr(
        agent_runs,
        "select",
        lambda *a, **k: [{"agent_name": "writer_revision", "latency_ms": 4000, "input_tokens": 10, "output_tokens": 20}],
    )

    assert client.get("/").status_code == 200
    assert client.get("/dashboard").status_code == 200
    assert client.get("/health").json() == {"status": "ok"}

    review = client.get("/articles/1/review")
    assert review.status_code == 200 and "Rubric" in review.text and "/seo-tips-guide" in review.text
    assert 'id="nav-home" href="/"' in review.text
    assert 'class="rail__link is-active" id="nav-new_brief"' in review.text

    edit_page = client.get("/articles/1/edit")
    assert edit_page.status_code == 200

    insights = client.get("/articles/1/insights")
    assert insights.status_code == 200 and "Pipeline insights" in insights.text and "Add more examples" in insights.text
    assert ">Rubric</h2>" not in insights.text
    assert 'class="rail__link is-active" id="nav-insights"' in insights.text

    insights_idx = client.get("/insights")
    assert insights_idx.status_code == 200 and "Pipeline insights" in insights_idx.text

    for fmt, marker in (("md", "# SEO Tips"), ("html", "FAQPage"), ("json", '"faqs"')):
        r = client.get(f"/api/articles/1/export?format={fmt}")
        assert r.status_code == 200 and marker in r.text

    # Empty state on /insights when no articles exist
    monkeypatch.setattr(articles, "select", lambda *a, **k: [])
    empty_insights = client.get("/insights")
    assert empty_insights.status_code == 200 and "Generate an article first" in empty_insights.text

    # Draft and approved review states render expected dynamic labels
    monkeypatch.setattr(articles, "get", lambda i: {**sample, "status": "draft", "critic_report_json": None})
    draft_review = client.get("/articles/1/review")
    assert draft_review.status_code == 200 and "Read the article, then edit or approve it." in draft_review.text

    monkeypatch.setattr(articles, "get", lambda i: {**sample, "status": "approved"})
    approved_review = client.get("/articles/1/review")
    assert approved_review.status_code == 200 and "Approved. Publish to unlock the exports." in approved_review.text
    assert 'class="stepper-pill stepper-pill--current is-pulsing" data-step-id="published"' in approved_review.text
    assert 'class="live-now" id="live-now" hidden' in approved_review.text
    assert 'data-action="publish"' in approved_review.text
    assert 'data-export="md"' not in approved_review.text

    # Public slug route serves the published article
    monkeypatch.setattr(articles, "select", lambda *a, **k: [dict(sample)])
    pub_page = client.get("/seo-tips-guide")
    assert pub_page.status_code == 200 and "# SEO Tips" in pub_page.text


def test_llm_fallback_to_gemini_on_429(monkeypatch):
    import httpx
    from types import SimpleNamespace
    from app.llm import client as llm_client

    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    resp = httpx.Response(429, request=req)

    def fail_groq(system, user, s):
        raise httpx.HTTPStatusError("429 Too Many Requests", request=req, response=resp)

    def ok_gemini(system, user, s):
        return '{"ok": true}', 12, 34

    monkeypatch.setattr(llm_client, "get_settings", lambda: SimpleNamespace(
        llm_provider="groq", groq_api_key="gsk_test", gemini_api_key="AIza_test"
    ))
    monkeypatch.setitem(llm_client.PROVIDERS, "groq", fail_groq)
    monkeypatch.setitem(llm_client.PROVIDERS, "gemini", ok_gemini)

    res = llm_client.call_llm("sys", "usr")
    assert res.text == '{"ok": true}' and res.input_tokens == 12 and res.output_tokens == 34

    # Also falls back to Gemini if Groq returns 404 (e.g. retired model in env)
    resp_404 = httpx.Response(404, request=req)
    monkeypatch.setitem(llm_client.PROVIDERS, "groq", lambda s, u, cfg: (_ for _ in ()).throw(
        httpx.HTTPStatusError("404 Not Found", request=req, response=resp_404)
    ))
    res_404 = llm_client.call_llm("sys", "usr")
    assert res_404.text == '{"ok": true}'
