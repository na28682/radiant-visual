"""Model backends. Standard library only (urllib), so nothing to install.

Providers:
  openai  OpenAI chat completions. If OPENAI_API_KEY is empty and PORTKEY_API_KEY plus
          PORTKEY_OPENAI_PROVIDER_SLUG are set, calls go through Portkey (same rule as the Visual Parser).
          Set RADIANT_VISUAL_FORCE_PORTKEY=true to prefer Portkey even when an OpenAI key exists.
  gemini  Google Gemini (GEMINI_API_KEY).
  ollama  A local Ollama server (no key). OLLAMA_BASE_URL, else localhost:11434, else host.docker.internal:11434.
  vllm    A local vLLM server such as the Grace HPRC tunnel: VLLM_BASE_URL (and VLLM_API_KEY), as in RADIANT-LLM.
"""
import base64
import json
import os
import re
import time
import urllib.error
import urllib.request

DEFAULT_MODELS = {"openai": "gpt-5.4", "gemini": "gemini-3.8-flash", "ollama": "gemma3", "vllm": ""}
PROVIDERS = tuple(DEFAULT_MODELS)
PORTKEY_BASE = "https://api.portkey.ai/v1"


class LLMError(RuntimeError):
    pass


def _post(url, headers, payload, timeout=600):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "User-Agent": "python-client/1.0", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:600]
        raise LLMError(f"HTTP {e.code} from {url.split('?')[0]}: {body}")
    except urllib.error.URLError as e:
        raise LLMError(f"Could not reach {url.split('?')[0]}: {e.reason}")


def _openai_route():
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    pk = os.environ.get("PORTKEY_API_KEY", "").strip()
    slug = os.environ.get("PORTKEY_OPENAI_PROVIDER_SLUG", "").strip()
    force = os.environ.get("RADIANT_VISUAL_FORCE_PORTKEY", "").lower() in ("1", "true", "yes")
    if pk and (force or not key):
        if not slug:
            raise LLMError("PORTKEY_API_KEY is set but PORTKEY_OPENAI_PROVIDER_SLUG is missing.")
        return {"key": pk, "base": PORTKEY_BASE, "prefix": f"@{slug}/"}
    if key:
        return {"key": key, "base": "https://api.openai.com/v1", "prefix": ""}
    raise LLMError("No key found. Set OPENAI_API_KEY, or PORTKEY_API_KEY and PORTKEY_OPENAI_PROVIDER_SLUG.")


def call_openai(model, system, user):
    r = _openai_route()
    out = _post(r["base"] + "/chat/completions", {"Authorization": f"Bearer {r['key']}"},
                {"model": r["prefix"] + model,
                 "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                 "response_format": {"type": "json_object"}})
    try:
        return out["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        raise LLMError(f"Unexpected reply: {json.dumps(out)[:400]}")


def _probe(base):
    """True if an OpenAI-compatible server answers at base (e.g. http://localhost:11434/v1)."""
    try:
        with urllib.request.urlopen(base.rsplit("/v1", 1)[0] + "/api/tags", timeout=1.5):
            return True
    except Exception:
        try:
            with urllib.request.urlopen(base + "/models", timeout=1.5):
                return True
        except Exception:
            return False


def ollama_base_url():
    env = os.environ.get("OLLAMA_BASE_URL", "").strip()
    if env:
        return env.rstrip("/")
    for host in ("localhost", "host.docker.internal"):
        base = f"http://{host}:11434/v1"
        if _probe(base):
            return base
    raise LLMError("No Ollama server found. Start Ollama, or set OLLAMA_BASE_URL (for example http://localhost:11434/v1).")


def call_compatible(base, key, model, system, user):
    """Chat call to any OpenAI-compatible server (Ollama, vLLM). Falls back to plain text mode if JSON mode is refused."""
    payload = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    try:
        out = _post(base + "/chat/completions", headers, {**payload, "response_format": {"type": "json_object"}})
    except LLMError as e:
        if "HTTP 400" not in str(e):
            raise
        out = _post(base + "/chat/completions", headers, payload)
    try:
        return out["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        raise LLMError(f"Unexpected reply: {json.dumps(out)[:400]}")


def call_ollama(model, system, user):
    return call_compatible(ollama_base_url(), "ollama", model, system, user)


def call_vllm(model, system, user):
    base = os.environ.get("VLLM_BASE_URL", "").strip().rstrip("/")
    if not base:
        raise LLMError("VLLM_BASE_URL is not set (for example http://host.docker.internal:8001/v1).")
    return call_compatible(base, os.environ.get("VLLM_API_KEY", "").strip(), model, system, user)


def call_gemini(model, system, user):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise LLMError("GEMINI_API_KEY is not set.")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    out = _post(url, {"x-goog-api-key": key},
                {"systemInstruction": {"parts": [{"text": system}]},
                 "contents": [{"role": "user", "parts": [{"text": user}]}],
                 "generationConfig": {"responseMimeType": "application/json"}})
    try:
        return "".join(p.get("text", "") for p in out["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError):
        raise LLMError(f"Unexpected reply: {json.dumps(out)[:400]}")


def _get(url, headers=None, timeout=6, tries=2):
    req = urllib.request.Request(url, headers={"User-Agent": "python-client/1.0", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as e:      # URLError covers HTTPError
        if tries > 1 and not isinstance(e, urllib.error.HTTPError):
            return _get(url, headers, timeout, tries - 1)
        raise LLMError(f"Could not list the models at {url.split('?')[0]}: {e}")


# Listed by OpenAI or Portkey, but not able to answer here: other kinds of model, dated copies, and names OpenAI has retired.
_NOT_CHAT = re.compile(r"\d{4}|audio|image|realtime|transcribe|tts|search|codex|cyber|law|healthcare|rosalind|-pro|instruct|live|latest|preview|turbo|32k")
_RETIRED = {"gpt-4", "gpt-4.1-nano", "gpt-5", "gpt-5-mini", "gpt-5-nano"}
_listed = {}


def _newest(name):
    return [-int(n) for n in (re.findall(r"\d+", name) + ["0", "0"])[:2]], name


def list_models(provider):
    """[{"id", "note"}] the chosen provider offers now, the default first. Raises LLMError when it is not set up."""
    if provider == "openai":
        r = _openai_route()
        known = _listed.get((r["base"], r["key"]))
        if known and time.time() - known[0] < 600:
            return known[1]
        ids = [m["id"] for m in _get(r["base"] + "/models", {"Authorization": f"Bearer {r['key']}"}).get("data", [])]
        ids = [i[len(r["prefix"]):] for i in ids if i.startswith(r["prefix"])]
        out = _ordered(provider, [i for i in ids if i.startswith("gpt-") and i not in _RETIRED and not _NOT_CHAT.search(i)])
        _listed[(r["base"], r["key"])] = (time.time(), out)
        return out
    if provider == "gemini":
        key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not key:
            raise LLMError("GEMINI_API_KEY is not set.")
        found = _get("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000", {"x-goog-api-key": key}).get("models", [])
        ids = [m["name"].split("/")[-1] for m in found if "generateContent" in m.get("supportedGenerationMethods", [])]
        return _ordered(provider, [i for i in ids if i.startswith("gemini-") and not re.search(r"image|tts|audio|live|embedding|robotics|computer|-\d{3}$", i)])
    if provider == "ollama":
        found = _get(ollama_base_url().rsplit("/v1", 1)[0] + "/api/tags").get("models", [])
        caps = {m["name"]: m.get("capabilities") for m in found}
        # Models that can read pictures come first, because the picture check needs one.
        ids = sorted((n for n, c in caps.items() if not c or "completion" in c), key=lambda n: "vision" not in (caps[n] or []))
        if not ids:
            raise LLMError("Ollama has no models yet. Get one with: ollama pull gemma3")
        return [{"id": n, "note": "no picture check" if caps[n] and "vision" not in caps[n] else ""} for n in ids]
    if provider == "vllm":
        base = os.environ.get("VLLM_BASE_URL", "").strip().rstrip("/")
        if not base:
            raise LLMError("VLLM_BASE_URL is not set.")
        key = os.environ.get("VLLM_API_KEY", "").strip()
        return [{"id": m["id"], "note": ""} for m in _get(base + "/models", {"Authorization": f"Bearer {key}"} if key else {}).get("data", [])]
    raise LLMError(f"Unknown provider {provider!r}.")


def _ordered(provider, ids):
    first = DEFAULT_MODELS[provider]
    ids = sorted(set(ids), key=_newest)
    return [{"id": i, "note": "default" if i == first else ""} for i in ([first] if first in ids or not ids else []) + [i for i in ids if i != first]]


def default_model(provider):
    """A local server only has the models someone installed, so its default is the first of those."""
    if provider in ("ollama", "vllm"):
        try:
            return list_models(provider)[0]["id"]
        except (LLMError, IndexError):
            pass
    return DEFAULT_MODELS.get(provider)


def make_llm(provider, model=None):
    """Return a function (system, user) -> text for the chosen provider."""
    model = model or default_model(provider)
    if provider == "openai":
        return lambda s, u: call_openai(model, s, u)
    if provider == "gemini":
        return lambda s, u: call_gemini(model, s, u)
    if provider == "ollama":
        return lambda s, u: call_ollama(model, s, u)
    if provider == "vllm":
        if not model:
            raise LLMError("vllm needs a model name: pass --model (the name your vLLM server is serving).")
        return lambda s, u: call_vllm(model, s, u)
    raise LLMError(f"Unknown provider {provider!r}. Use one of: {', '.join(PROVIDERS)} (or --spec for a ready-made spec).")


def make_reader(provider, model=None):
    """Return a function (system, user, image bytes, mime) -> text for a model that can see pictures."""
    model = model or default_model(provider)
    if provider not in PROVIDERS or not model:
        raise LLMError("Choose a language model that can read pictures.")

    def read(system, user, image, mime="image/png"):
        data = base64.b64encode(image).decode("ascii")
        if provider == "gemini":
            key = os.environ.get("GEMINI_API_KEY", "").strip()
            if not key:
                raise LLMError("GEMINI_API_KEY is not set.")
            out = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", {"x-goog-api-key": key},
                        {"systemInstruction": {"parts": [{"text": system}]},
                         "contents": [{"role": "user", "parts": [{"text": user}, {"inlineData": {"mimeType": mime, "data": data}}]}],
                         "generationConfig": {"responseMimeType": "application/json"}}, timeout=120)
            try:
                return "".join(p.get("text", "") for p in out["candidates"][0]["content"]["parts"])
            except (KeyError, IndexError):
                raise LLMError(f"Unexpected reply: {json.dumps(out)[:400]}")
        if provider == "openai":
            r = _openai_route()
            base, key, name = r["base"], r["key"], r["prefix"] + model
        elif provider == "ollama":
            base, key, name = ollama_base_url(), "ollama", model
        else:
            base, key, name = os.environ.get("VLLM_BASE_URL", "").strip().rstrip("/"), os.environ.get("VLLM_API_KEY", "").strip(), model
            if not base:
                raise LLMError("VLLM_BASE_URL is not set.")
        out = _post(base + "/chat/completions", {"Authorization": f"Bearer {key}"} if key else {},
                    {"model": name, "messages": [{"role": "system", "content": system}, {"role": "user", "content": [
                        {"type": "text", "text": user}, {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{data}"}}]}],
                     "response_format": {"type": "json_object"}}, timeout=120)
        try:
            return out["choices"][0]["message"]["content"]
        except (KeyError, IndexError):
            raise LLMError(f"Unexpected reply: {json.dumps(out)[:400]}")
    return read
