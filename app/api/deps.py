from fastapi import Depends, HTTPException

from app.core.ui_config import enrich_article
from app.db.repositories.agent_runs import agent_runs
from app.db.repositories.articles import articles


def article_or_404(id: int) -> dict:
    row = articles.get(id)
    if not row:
        raise HTTPException(404, "Article not found")
    return row


def article_full(article: dict = Depends(article_or_404)) -> dict:
    """Article plus its agent_runs and computed presentation fields. Shared by the API and the web page."""
    runs = agent_runs.select(article_id=article["id"], order="id", desc=False)
    return enrich_article({**article, "agent_runs": runs})
