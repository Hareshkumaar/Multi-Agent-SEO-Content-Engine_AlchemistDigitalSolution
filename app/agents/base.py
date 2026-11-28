"""BaseAgent runs every agent: build prompt, call LLM, validate, log the run, persist, return changed state.
A new agent is one small subclass: a name, a schema, a prompt file and three tiny hooks."""
import json
from pathlib import Path

from pydantic import BaseModel

from app.db.repositories.agent_runs import agent_runs
from app.db.repositories.articles import articles
from app.llm.validated import call_validated

PROMPTS = Path(__file__).parent / "prompts"
SYSTEM = "You are one specialised agent inside a content pipeline. Output ONLY valid JSON."


def render(template: str, **values) -> str:
    """Fill {{placeholders}}. Non-string values are dumped as JSON."""
    for key, v in values.items():
        template = template.replace("{{" + key + "}}", v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))
    return template


class BaseAgent:
    name: str = ""
    rerun_name: str | None = None          # agent_runs label when running again after Critic feedback
    schema: type[BaseModel]

    # ---- hooks each agent overrides ----
    def variables(self, state: dict) -> dict:
        raise NotImplementedError

    def state_update(self, obj: BaseModel, state: dict) -> dict:
        return {}

    def db_update(self, obj: BaseModel, state: dict) -> dict:
        return {}

    def log_feedback(self, obj: BaseModel, state: dict) -> dict | None:
        return None

    # ---- shared behaviour ----
    def prompt(self, state: dict) -> str:
        text = (PROMPTS / f"{self.name}.md").read_text(encoding="utf-8")
        schema = json.dumps(self.schema.model_json_schema())
        return render(text, **self.variables(state)) + "\n\nReturn ONLY JSON matching this JSON schema:\n" + schema

    def run(self, state: dict) -> dict:
        obj, usage = call_validated(SYSTEM, self.prompt(state), self.schema)
        is_rerun = bool(state.get("feedback"))   # Critic feedback exists only after the first audit
        label = self.rerun_name if (is_rerun and self.rerun_name) else self.name
        agent_runs.log(state["article_id"], label, usage, self.log_feedback(obj, state))
        if fields := self.db_update(obj, state):
            articles.update(state["article_id"], fields)
        return self.state_update(obj, state)
