"""Load a .env file the way the RADIANT-LLM tools do. Standard library only.

Looked up in this order (first file found wins; variables already set in the environment are never overwritten):
  1. RADIANT_VISUAL_ENV_FILE
  2. /env/.env      (Docker: mount a config folder at /env)
  3. ./.env
  4. .env in the project folder, when the app is started from somewhere else
Keys are only ever read from the environment, never written to any output.
"""
import os

CANDIDATES = ("/env/.env", ".env", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))


def parse(text):
    out = {}
    for line in text.splitlines():
        line = line.strip().lstrip("\ufeff")
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if k.startswith("export "):
            k = k[7:].strip()
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        elif " #" in v:
            v = v.split(" #", 1)[0].rstrip()
        if k:
            out[k] = v
    return out


_ours = {}          # variables that came from the file, so a later edit of the file may change them
_seen = [None]      # (path, modified time) at the last load


def _find(path=None):
    explicit = path or os.environ.get("RADIANT_VISUAL_ENV_FILE", "").strip()
    for p in [explicit] if explicit else CANDIDATES:
        if p and os.path.isfile(p):
            return p
    return None


def load(path=None):
    """Load one .env file into os.environ. Returns the path used, or None."""
    p = _find(path)
    if not p:
        return None
    _seen[0] = (p, os.stat(p).st_mtime_ns)
    with open(p, encoding="utf-8") as f:
        new = {k: v for k, v in parse(f.read()).items() if v != ""}
    for k, v in list(_ours.items()):
        if k not in new and os.environ.get(k) == v:
            del os.environ[k], _ours[k]
    for k, v in new.items():
        if not os.environ.get(k) or (k in _ours and os.environ[k] == _ours[k]):
            os.environ[k] = _ours[k] = v
    return p


def refresh():
    """Load the file again if it changed, so a new key works without a restart."""
    try:
        p = _find()
        if p and (p, os.stat(p).st_mtime_ns) != _seen[0]:
            load()
    except OSError:
        pass
