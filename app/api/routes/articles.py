from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import article_full, article_or_404
from app.core.constants import ALLOWED, LIST_COLS
from app.core.ui_config import enrich_article, get_ui_config
from app.db.repositories.articles import articles
from app.schemas.api import ArticleUpdate, StatusUpdate

router = APIRouter(tags=["articles"])


@router.get("/config")
def get_config():
    return get_ui_config()


@router.get("/stats")
def get_stats():
    try:
        rows = articles.select("quality_score")
    except Exception:
        return {"average_score": None, "total_articles": 0}
    scores = [r["quality_score"] for r in rows if r.get("quality_score") is not None]
    avg = round(sum(scores) / len(scores)) if scores else None
    return {"average_score": avg, "total_articles": len(rows)}


@router.get("/articles")
def list_articles(status: str | None = None):
    return articles.select(LIST_COLS, status=status)


@router.get("/articles/{id}")
def get_article(article: dict = Depends(article_full)):
    return article


@router.patch("/articles/{id}/status")
def set_status(body: StatusUpdate, article: dict = Depends(article_or_404)):
    if body.status not in ALLOWED.get(article["status"], []):
        raise HTTPException(400, f"Cannot move from {article['status']} to {body.status}")
    fields: dict = {"status": body.status}
    if body.status == "published":
        fields["published_at"] = datetime.now(timezone.utc).isoformat()
    try:
        updated = articles.update(article["id"], fields)
    except Exception:
        # Fallback if the Supabase table has not added published_at yet.
        updated = articles.update(article["id"], {"status": body.status})
        if body.status == "published" and "published_at" not in updated:
            updated["published_at"] = fields["published_at"]
    return enrich_article(updated)


@router.put("/articles/{id}")
def save_edits(body: ArticleUpdate, article: dict = Depends(article_or_404)):
    return enrich_article(articles.update(article["id"], body.model_dump(exclude_none=True)))
