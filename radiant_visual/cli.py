"""Command line: list, make, render, check, serve."""
import argparse
import json
import os
import sys

from . import env, extract, grounding, illustrate, llm as llmmod, looks, spec as S
from .kb import KB
from .render import page


def _kb(args):
    return KB(args.kb)


def _write(path, text):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def cmd_list(a):
    for p in _kb(a).papers():
        print(f'{p["source"]:<22} chunks={p["chunks"]:<5} figures={p["figures"]:<4} {p["title"][:70]}')


def _report(summ):
    print(f'Grounding: {summ["matched"]} of {summ["total"]} source excerpts found '
          f'(exact {summ["exact"]}, close {summ["close"]}, wrong page {summ["wrong_page"]}, missing {summ["missing"]}).')
    for where, n in summ["unsupported_numbers"]:
        print(f"  number {n} in '{where}' is not in its evidence quotes")


def _flux(a, spec):
    """Draw every panel with FLUX when a key is set, unless --no-flux."""
    if a.no_flux:
        return
    if not illustrate.enabled():
        if a.illustrate:
            sys.exit("Error: --illustrate needs BFL_API_KEY.")
        print("BFL_API_KEY is not set, so FLUX is off and the exact drawings are used.")
        return
    for p in spec.get("panels", []):
        p["style"] = a.look
    n = illustrate.attach(spec, model=a.flux_model, cache_dir=os.path.join(os.path.dirname(os.path.abspath(a.out)), "flux_cache"),
                          on_error=lambda pid, e: print(f"  FLUX skipped panel {pid}: {e}"))
    print(f"FLUX pictures: {n} of {len(spec.get('panels', []))} panels")


def cmd_make(a):
    try:
        _make(a)
    except (llmmod.LLMError, ValueError) as e:
        sys.exit(f"Error: {e}")


def _make(a):
    kb = _kb(a)
    if a.spec:
        spec = json.load(open(a.spec, encoding="utf-8"))
        errs = S.validate(spec)
        if errs:
            sys.exit("Spec problems:\n- " + "\n- ".join(errs))
        extract.finish(spec, kb.meta.get(a.paper, {}), a.paper, "manual", "")
        summ = grounding.check_spec(spec, kb.page_texts(a.paper))
        log = []
    else:
        fn = llmmod.make_llm(a.provider, a.model)
        spec, summ, log = extract.build_spec(kb, a.paper, fn, focus=a.focus, max_chars=a.max_chars,
                                             strict=a.strict, provider=a.provider,
                                             model=a.model or llmmod.DEFAULT_MODELS.get(a.provider, ""))
    if a.spec_out:
        _write(a.spec_out, json.dumps(spec, indent=1, ensure_ascii=False))
    _flux(a, spec)      # after the spec is saved, so the big images are not stored in the spec file
    _write(a.out, page.render_page(spec, summ))
    _report(summ)
    for entry in log:
        if entry.get("problems"):
            print(f'Attempt {entry["attempt"]}: {len(entry["problems"])} problem(s) found by the checker')
    print("Wrote", a.out)


def cmd_render(a):
    kb = _kb(a)
    spec = json.load(open(a.spec, encoding="utf-8"))
    errs = S.validate(spec)
    if errs:
        sys.exit("Spec problems:\n- " + "\n- ".join(errs))
    src = spec["paper"].get("source", "")
    summ = grounding.check_spec(spec, kb.page_texts(src))
    _flux(a, spec)
    _write(a.out, page.render_page(spec, summ))
    _report(summ)
    print("Wrote", a.out)


def cmd_check(a):
    kb = _kb(a)
    spec = json.load(open(a.spec, encoding="utf-8"))
    src = spec["paper"].get("source", "")
    summ = grounding.check_spec(spec, kb.page_texts(src))
    _report(summ)
    for p in spec["panels"]:
        for e in p.get("evidence", []):
            if e.get("status") not in ("exact", "close"):
                print(f'  [{p["id"]}] p.{e["page"]} {e["status"]}: {e["quote"][:90]}')
    sys.exit(0 if summ["missing"] == 0 and summ["wrong_page"] == 0 else 1)


def cmd_serve(a):
    from .server import serve
    serve(_kb(a), a.port, a.out_dir, a.host)


def cmd_chat(a):
    from .chat_server import serve
    serve(a.kb or [], a.port, a.out_dir, a.host)


def main(argv=None):
    env.load()
    ap = argparse.ArgumentParser(prog="radiant_visual", description="Turn parsed research papers into visual explainers.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def kbarg(p, required=True):
        p.add_argument("--kb", action="append", required=required,
                       help="Visual Parser output folder (01_chunks_kb.jsonl etc.). Repeat to merge several folders.")
    def fluxarg(p):
        p.add_argument("--no-flux", action="store_true", help="use only the exact drawings, even when BFL_API_KEY is set")
        p.add_argument("--illustrate", action="store_true", help="stop with an error when BFL_API_KEY is missing")
        p.add_argument("--look", choices=list(looks.LOOKS), default=looks.DEFAULT, help="visual style of the pictures")
        p.add_argument("--flux-model", help="FLUX endpoint name, default flux-2-pro (or BFL_MODEL)")
    p = sub.add_parser("list", help="list the papers in the knowledge base"); kbarg(p); p.set_defaults(fn=cmd_list)
    p = sub.add_parser("make", help="build a visual page for one paper"); kbarg(p)
    p.add_argument("--paper", required=True, help="source name, e.g. 1167010.pdf")
    p.add_argument("--provider", choices=list(llmmod.PROVIDERS), default="openai")
    p.add_argument("--model")
    p.add_argument("--spec", help="use a ready-made spec JSON instead of calling a model")
    p.add_argument("--focus", help="what the page should concentrate on")
    p.add_argument("--max-chars", type=int, default=120000)
    p.add_argument("--strict", action="store_true", help="drop panels none of whose quotes were found")
    p.add_argument("--out", default="out/visual.html"); p.add_argument("--spec-out")
    fluxarg(p)
    p.set_defaults(fn=cmd_make)
    p = sub.add_parser("render", help="render a spec JSON to HTML and check its quotes"); kbarg(p)
    p.add_argument("--spec", required=True); p.add_argument("--out", default="out/visual.html"); fluxarg(p); p.set_defaults(fn=cmd_render)
    p = sub.add_parser("check", help="check a spec's quotes against the knowledge base"); kbarg(p)
    p.add_argument("--spec", required=True); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("serve", help="run the small web app"); kbarg(p)
    p.add_argument("--port", type=int, default=8070); p.add_argument("--host", default=os.environ.get("RADIANT_VISUAL_HOST", "127.0.0.1"))
    p.add_argument("--out-dir", default="out"); p.set_defaults(fn=cmd_serve)
    p = sub.add_parser("chat", help="run the chat app: questions and ideas in, FLUX pictures out"); kbarg(p, required=False)
    p.add_argument("--port", type=int, default=8070); p.add_argument("--host", default=os.environ.get("RADIANT_VISUAL_HOST", "127.0.0.1"))
    p.add_argument("--out-dir", default="out"); p.set_defaults(fn=cmd_chat)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
