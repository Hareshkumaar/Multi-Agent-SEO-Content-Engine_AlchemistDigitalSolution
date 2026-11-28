"""Every provider exposes complete(system, user, settings) -> (text, input_tokens, output_tokens)."""
from app.llm.providers import gemini, groq

PROVIDERS = {"groq": groq.complete, "gemini": gemini.complete}
