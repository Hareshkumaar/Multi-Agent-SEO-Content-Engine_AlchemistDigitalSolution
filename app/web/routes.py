from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.templating import Jinja2Templates

from app.api.deps import article_full, article_or_404
from app.core import constants as c
from app.core.ui_config import build_rubric_rows, build_slug_url, compute_steps, enrich_article, get_ui_config
from app.db.repositories.articles import articles

router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")
templates.env.globals.update({
    k: getattr(c, k)
    for k in (
        "PASS_SCORE", "TITLE_MAX", "DESC_MAX", "LABELS", "PIPELINE", "MODES",
        "STATUSES", "ALLOWED", "ACTION_LABELS", "EXPORT_FORMATS", "EXPORTABLE", "RUBRIC",
    )
})


def _latest_article_id() -> int | None:
    try:
        rows = articles.select("id, created_at")
        return rows[0]["id"] if rows else None
    except Exception:
        return None


def _ctx(request: Request, **extra) -> dict:
    ui = get_ui_config()
    return {"request": request, "ui": ui, **extra}


@router.get("/")
def landing_page(request: Request):
    return templates.TemplateResponse(request, "welcome.html", _ctx(request, active_nav="landing"))


@router.get("/dashboard")
def dashboard_page(request: Request):
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        _ctx(request, active_nav="new_brief", current_article_id=_latest_article_id()),
    )


@router.get("/articles/{id}/review")
@router.get("/articles/{id}/edit")
def article_page(request: Request, id: int):
    ui = get_ui_config()
    a = article_full(article_or_404(id))
    report = a.get("critic_report_json") or {}
    edit_mode = request.url.path.endswith("/edit") and a.get("status") == "draft"
    return templates.TemplateResponse(
        request,
        "article.html",
        _ctx(
            request,
            a=a,
            report=report,
            rubric_rows=build_rubric_rows(report, ui),
            steps=compute_steps(a.get("status", "draft"), ui),
            edit_mode=edit_mode,
            active_nav="new_brief",
            current_article_id=id,
        ),
    )


@router.get("/articles/{id}/insights")
def article_insights_page(request: Request, id: int):
    ui = get_ui_config()
    a = article_full(article_or_404(id))
    report = a.get("critic_report_json") or {}
    brief = a.get("research_brief_json") or {}
    return templates.TemplateResponse(
        request,
        "insights.html",
        _ctx(
            request,
            a=a,
            report=report,
            brief=brief,
            rubric_rows=build_rubric_rows(report, ui),
            active_nav="insights",
            current_article_id=id,
        ),
    )


@router.get("/insights")
def insights_index_page(request: Request):
    ui = get_ui_config()
    latest_id = _latest_article_id()
    if latest_id is not None:
        a = article_full(article_or_404(latest_id))
        a = enrich_article(a, ui)
        report = a.get("critic_report_json") or {}
        brief = a.get("research_brief_json") or {}
        rubric_rows = build_rubric_rows(report, ui)
    else:
        a, report, brief, rubric_rows = None, {}, {}, []
    return templates.TemplateResponse(
        request,
        "insights.html",
        _ctx(
            request,
            a=a,
            report=report,
            brief=brief,
            rubric_rows=rubric_rows,
            active_nav="insights",
            current_article_id=latest_id,
        ),
    )


@router.get("/{slug}")
def public_article_page(request: Request, slug: str):
    ui = get_ui_config()
    target = f"{ui['site']['base_url'].rstrip('/')}/{slug}"
    try:
        rows = articles.select("*", status="published")
    except Exception:
        rows = []
    match = next((r for r in rows if build_slug_url(r, ui["site"]["base_url"]) == target), None)
    if not match:
        raise HTTPException(404, "Article not found")
    return templates.TemplateResponse(request, "public_article.html", _ctx(request, a=enrich_article(match, ui)))
