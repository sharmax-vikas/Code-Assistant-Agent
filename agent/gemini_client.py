import os
from typing import Optional, List

# We support both vertexai (GCP hosted) and google-generativeai (public) depending on env vars.
# If VERTEX set, use Vertex AI; else, use google-generativeai.

_GEMINI_MODEL_DEFAULT = os.getenv("GEMINI_MODEL", "gemini-1.5-flash-latest")

# Common aliases and recommended fallbacks
_MODEL_ALIASES = {
    # Legacy names -> latest
    "gemini-1.5-flash": "gemini-1.5-flash-latest",
    "gemini-1.5-pro": "gemini-1.5-pro-latest",
    "gemini-pro": "gemini-1.5-pro-latest",
    "gemini-pro-1.5": "gemini-1.5-pro-latest",
    # Experimental/2.x suggestions (do not override 2.5 stable)
    "gemini-2.0-flash": "gemini-2.0-flash-exp",
    "gemini-2.0-pro": "gemini-2.0-pro-exp",
}

_FALLBACK_MODELS = [
    "gemini-1.5-flash-latest",
    "gemini-1.5-pro-latest",
    "gemini-2.0-flash-exp",
    "gemini-2.0-pro-exp",
]


def _get_api_key() -> str:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY/GOOGLE_API_KEY in environment (.env)")
    return api_key


def _ensure_env_loaded() -> None:
    # Optional: load from .env if python-dotenv is installed
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv()
    except Exception:
        # It's fine if dotenv is not available
        pass


class _PublicGemini:
    def __init__(self, model: str):
        import google.generativeai as genai

        _ensure_env_loaded()
        genai.configure(api_key=_get_api_key())
        self._genai = genai
        self.model_name = _resolve_model_name(model)
        self.model = self._genai.GenerativeModel(self.model_name)

    def generate(self, prompt: str) -> str:
        # Try the primary model, then retry with alternates if needed
        tried: List[str] = []
        candidates = [self.model_name]
        # If name lacks -latest and is 1.5*, try adding -latest as a second try
        if self.model_name.startswith("gemini-1.5") and not self.model_name.endswith("-latest"):
            candidates.append(self.model_name + "-latest")
        # Add global fallbacks, excluding duplicates
        for m in _FALLBACK_MODELS:
            if m not in candidates:
                candidates.append(m)

        last_err: Optional[Exception] = None
        for name in candidates:
            try:
                if name != self.model_name:
                    self.model = self._genai.GenerativeModel(name)
                    self.model_name = name
                resp = self.model.generate_content(prompt)
                try:
                    return resp.text or ""
                except Exception:
                    return str(resp)
            except Exception as e:
                tried.append(name)
                last_err = e
                continue

        raise RuntimeError(
            f"Gemini generation failed for models: {', '.join(tried)}. Last error: {last_err}"
        )


# Simple strategy selector; can be extended later for Vertex

def _make_model(model: Optional[str] = None):
    return _PublicGemini(model or _GEMINI_MODEL_DEFAULT)


def generate_code(prompt: str, language: Optional[str] = None, model: Optional[str] = None) -> str:
    """
    Generate code using Gemini given a natural-language prompt.
    """
    sys_prompt = "You are a helpful coding assistant. Return only code unless asked for explanation."
    lang_prefix = f" in {language}" if language else ""
    final_prompt = (
        f"{sys_prompt}\n\nTask: Generate a concise, correct, runnable code snippet{lang_prefix}.\n"
        f"Requirements:\n- Be minimal but complete.\n- Include brief comments if needed.\n- Avoid placeholders.\n\nUser prompt:\n{prompt}\n"
    )
    model_client = _make_model(model)
    return model_client.generate(final_prompt)


def ask_model(prompt: str, model: Optional[str] = None) -> str:
    model_client = _make_model(model)
    return model_client.generate(prompt)


def _resolve_model_name(name: str) -> str:
    # Map known aliases
    # Accept names from list_models like 'models/gemini-2.5-flash'
    clean = name.split("/", 1)[-1] if name.startswith("models/") else name
    mapped = _MODEL_ALIASES.get(clean, clean)
    # Prefer -latest variants for 1.5 where applicable
    if mapped.startswith("gemini-1.5") and not mapped.endswith("-latest"):
        return mapped + "-latest"
    return mapped


def list_available_models() -> list[dict]:
    """Return available Gemini models and their supported generation methods.

    Shape: [{"name": str, "methods": [str]}]
    """
    _ensure_env_loaded()
    import google.generativeai as genai

    genai.configure(api_key=_get_api_key())
    models = []
    for m in genai.list_models():
        methods = []
        try:
            methods = list(getattr(m, "supported_generation_methods", []) or [])
        except Exception:
            pass
        models.append({"name": getattr(m, "name", "unknown"), "methods": methods})
    return models
