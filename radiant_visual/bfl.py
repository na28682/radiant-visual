"""Black Forest Labs (FLUX) image client. Standard library only.

Flow (from docs.bfl.ai): POST {base}/v1/{model} with header x-key -> {"id", "polling_url"}; poll polling_url until
status is "Ready"; the image is at result.sample and expires after about 10 minutes, so it is downloaded at once.

Environment: BFL_API_KEY (required), BFL_API_BASE (default https://api.bfl.ai; EU-only: https://api.eu.bfl.ai,
US-only: https://api.us.bfl.ai), BFL_MODEL (default flux-2-pro; flux-2-flex, the FLUX.2 model for typography, flux-3-image and flux-3.1-image also work).
"""
import json
import os
import time
import urllib.error
import urllib.request

DEFAULT_BASE = "https://api.bfl.ai"
DEFAULT_MODEL = "flux-2-pro"
PRICE = {"flux-2-pro": 3, "flux-2-flex": 5}       # credits for a picture of up to 1 megapixel, from bfl.ai/pricing, December 2026
FAILED = {"Error", "Failed", "Request Moderated", "Content Moderated", "No Card Generated", "Task not found"}


class BFLError(RuntimeError):
    pass


def _request(url, key, payload=None, timeout=120):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"x-key": key, "accept": "application/json",
                                                          "Content-Type": "application/json",
                                                          "User-Agent": "python-client/1.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:        # too many concurrent requests: back off and retry
                time.sleep(2 ** attempt)
                continue
            body = e.read().decode("utf-8", "replace")[:400]
            hint = " (insufficient credits)" if e.code == 402 else ""
            raise BFLError(f"HTTP {e.code} from {url.split('?')[0]}{hint}: {body}")
        except urllib.error.URLError as e:
            raise BFLError(f"Could not reach {url.split('?')[0]}: {e.reason}")


def generate(prompt, width=1024, height=768, model=None, seed=None, poll_every=0.5, timeout=180):
    """Return (image_bytes, info). Raises BFLError."""
    key = os.environ.get("BFL_API_KEY", "").strip()
    if not key:
        raise BFLError("BFL_API_KEY is not set.")
    base = os.environ.get("BFL_API_BASE", DEFAULT_BASE).strip().rstrip("/")
    model = model or os.environ.get("BFL_MODEL", "").strip() or DEFAULT_MODEL
    payload = {"prompt": prompt, "width": width, "height": height}
    if model.startswith("flux-3"):          # these endpoints reject unknown fields, and have no seed
        if model.startswith("flux-3.1"):
            payload["output_format"] = "png"
        else:
            payload["grounding"] = False    # on by default there; the picture must only use the spec
    else:
        payload["output_format"] = "png"
        if "flex" in model:
            payload["prompt_upsampling"] = False    # on by default; it would reword the labels
        elif "pro" in model or "max" in model:
            payload["disable_pup"] = True           # the same switch under another name, also on by default
        if seed is not None:
            payload["seed"] = seed
    sub = json.loads(_request(f"{base}/v1/{model}", key, payload))
    poll = sub.get("polling_url")
    if not poll:
        raise BFLError(f"Unexpected reply: {json.dumps(sub)[:300]}")
    deadline = time.time() + timeout
    while time.time() < deadline:
        st = json.loads(_request(poll, key))
        status = st.get("status")
        if status == "Ready":
            url = (st.get("result") or {}).get("sample")
            if not url:
                raise BFLError("Ready but no result.sample in the reply.")
            req = urllib.request.Request(url, headers={"User-Agent": "python-client/1.0"})           # delivery URL: no key needed, expires in ~10 minutes
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    return r.read(), {"model": model, "id": sub.get("id"), "cost": sub.get("cost")}
            except urllib.error.URLError as e:
                raise BFLError(f"Could not download the image: {e}")
        if status in FAILED:
            raise BFLError(f"Generation ended with status {status!r}: {json.dumps(st.get('details'))[:200]}")
        time.sleep(poll_every)
    raise BFLError("Timed out waiting for the image.")
