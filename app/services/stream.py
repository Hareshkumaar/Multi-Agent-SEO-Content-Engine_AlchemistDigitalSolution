"""Server-Sent Events helper that runs the graph and reports each finished step."""
import json

from app.core.constants import LABELS, PIPELINE
from app.core.ui_config import get_ui_config
from app.pipeline.graph import graph
from app.pipeline.routing import next_node

SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"}


def sse(data: dict) -> str:
    return "data: " + json.dumps(data) + "\n\n"


def _agent_detail(node: str) -> str:
    cfg = get_ui_config()
    match = next((a for a in cfg["agents"] if a["id"] == node), None)
    return match["running_detail"] if match else ""


def run_stream(init: dict):
    aid, state = init["article_id"], dict(init)
    cfg = get_ui_config()
    first = PIPELINE[0]
    yield sse({
        "article_id": aid,
        "node": "start",
        "next": first,
        "detail": _agent_detail(first) or cfg["progress"]["starting_message"],
    })
    try:
        for update in graph.stream(init, stream_mode="updates"):
            node, changes = next(iter(update.items()))
            state.update(changes)
            nxt = next_node(node, state)
            if node == "critic" and nxt == "writer":
                detail = cfg["progress"]["revision_message"]
            elif nxt == "done":
                detail = cfg["progress"]["done_message"]
            else:
                detail = _agent_detail(nxt)
            yield sse({
                "article_id": aid,
                "node": node,
                "label": LABELS[node],
                "next": nxt,
                "score": changes.get("score"),
                "detail": detail,
            })
    except Exception as e:  # surface any agent failure to the UI instead of a dead stream
        detail = ""
        resp = getattr(e, "response", None)
        if resp is not None:
            try:
                err_json = resp.json()
                detail = err_json.get("error", {}).get("message", "") or resp.text[:200]
            except Exception:
                detail = resp.text[:200]
        msg = (f"{e} — {detail}" if detail else str(e))[:300] or cfg["progress"]["error"]
        yield sse({"article_id": aid, "node": "error", "error": msg, "message": msg, "detail": msg})
        return
    yield sse({"article_id": aid, "node": "done", "detail": cfg["progress"]["done_message"]})
