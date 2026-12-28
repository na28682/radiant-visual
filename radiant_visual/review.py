"""Check a finished picture: a model that can see reads it back, and code compares that with what was asked for.

Three published ideas, written from scratch for this app:
 - a critic looks at every picture and its findings go into the next prompt (PaperBanana, arXiv 2601.23265);
 - labels are scored by recall and character errors against the wanted labels, 0.7 and 0.3 (arXiv 2606.28406);
 - a diagram is read back into boxes and arrows, and arrows count only in the right direction (SciFlow-Bench, arXiv 2602.09809).
The reader is never shown the wanted labels of a diagram, so it cannot read them into the picture. It can still misread:
a clean result means that no fault was found, not that there is none.
"""
import re
import unicodedata

from .extract import parse_json

CLOSE = 0.30        # largest normalised edit distance at which a text still counts as an attempt at a label

SYSTEM = (
    "You inspect technical pictures. You report only what is visible. You copy lettering letter by letter, with every "
    "misspelling, missing letter and garbled word exactly as drawn: never correct it or guess what was meant. You output only valid JSON."
)

_TEXTS = '''"texts": [str] (every piece of lettering in the picture, in reading order. One entry per label, box line or number; join a label
          that wraps over two lines. Copy mistakes exactly.)'''
_FAULTS = '''"faults": [str] (0 to 4 short notes on visible drawing faults: lettering cut off at the edge, overlapping labels, lines that end
          nowhere, parts that float. [] when there are none. Not about spelling, style or taste.)'''

DOCS = {
    "flow": f'''{{{_TEXTS},
 "arrows": [{{"from": str, "to": str}}] (every arrow or connecting line, using the lettering of the shapes it joins. "to" is the end with
          the arrowhead. Trace each line from end to end.),
 {_FAULTS}}}''',
    "bars": f'''{{{_TEXTS},
 "bars": [{{"label": str, "value": str (the number printed at this bar), "length": number (its length from the baseline, where the longest bar is 100)}}],
 {_FAULTS}}}''',
    "plain": f"{{{_TEXTS},\n {_FAULTS}}}",
    "concept": f'''{{{_TEXTS},
 "parts": [{{"no": int, "seen": true or false, "x": int, "y": int}}] (one entry for every part in the list below. "seen" is true only when you
          can point at it. "x" and "y" are a point on the part itself, 0 to 1000 from the left edge and from the top edge.),
 {_FAULTS}}}''',
}


def norm(s):
    s = unicodedata.normalize("NFKC", str(s)).lower().replace("&", " ")
    s = re.sub(r"[\u2010-\u2015\-/_]", " ", s)
    return " ".join(w for w in re.sub(r"[^\w\s.%]|\.(?!\d)", "", s).split() if w != "and")


def _nums(s):
    return re.findall(r"\d+(?:\.\d+)?", norm(s))


def distance(a, b):
    """Edit distance divided by the longer length, after normalising case, spacing and punctuation."""
    a, b = norm(a), norm(b)
    if a == b:
        return 0.0
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1] / max(len(a), len(b), 1)


def labels(p):
    """The lettering that the FLUX prompt asks for (see illustrate). The same label can be wanted more than once."""
    t, out = p.get("type"), [p.get("title", "")]
    if t == "concept":
        return []
    if t == "flow":
        ids = {n.get("id") for n in p.get("nodes", [])}
        out += [n.get("label", "") for n in p.get("nodes", [])] + [g.get("label", "") for g in p.get("groups", [])]
        out += [e["label"] for e in p.get("edges", []) if e.get("label") and e.get("from") in ids and e.get("to") in ids]
    elif t == "venn3":
        out += [s.get("label", "") for s in p.get("sets", [])] + [x for r in p.get("regions", {}).values() for x in r]
    elif t == "bars":
        for i in p.get("items", []):
            out += [i.get("label", ""), value(p, i)]
    elif t == "table":
        out += p.get("columns", []) + [c for r in p.get("rows", []) for c in (r["cells"] if isinstance(r, dict) else r)]
    else:
        out += [s.get("title", "") for s in p.get("items", [])]
    return [" ".join(str(x).split()) for x in out if str(x).strip()]


def value(p, item):
    unit = p.get("unit", "")
    return (str(item.get("value")) + ("" if unit == "%" else " ") + unit).strip()


def too_dense(p):
    """Why FLUX is likely to garble this panel, or "". Long or many texts are what image models get wrong most."""
    want = labels(p)
    if len(want) > 18:
        return f"it has {len(want)} labels"
    if any(len(x) > 60 for x in want[1:]):
        return "some of its labels are whole sentences"
    return ""


def _compare_labels(want, got):
    """Pair wanted labels with read texts, best first. Numbers must be identical: 0.1% for 0.5% is never a small slip."""
    pairs = sorted((distance(w, g), i, j) for i, w in enumerate(want) for j, g in enumerate(got))
    res, used = {}, set()
    for d, i, j in pairs:
        if d > CLOSE or i in res or j in used or _nums(want[i]) != _nums(got[j]):
            continue
        res[i] = (d, got[j])
        used.add(j)
    inside = set()
    for i, w in enumerate(want):        # a label that the reader joined to its neighbour
        if i not in res and norm(w):
            for j, g in enumerate(got):
                if re.search(rf"(?<![\w.]){re.escape(norm(w))}(?![\w%]|\.\d)", norm(g)):
                    res[i] = (0.0, w)
                    inside.add(j)
                    break
    wrong = [{"want": want[i], "got": g} for i, (d, g) in sorted(res.items()) if d > 0]
    missing = [w for i, w in enumerate(want) if i not in res]
    extra = [g for j, g in enumerate(got) if j not in used and j not in inside and norm(g)]
    n = len(want)
    recall = len(res) / n if n else 1
    slip = sum(d for d, _ in res.values()) / len(res) if res else 1
    return {"right": n - len(missing) - len(wrong), "wanted": n, "wrong": wrong, "missing": missing, "extra": extra,
            "text": 0.7 * recall + 0.3 * (1 - slip)}


def _compare_arrows(p, arrows):
    name = {n.get("id"): n.get("label", "") for n in p.get("nodes", [])}
    names = list(dict.fromkeys(name.values()))

    def find(x):
        best = min(names, key=lambda n: distance(n, x), default=None)
        return best if best is not None and distance(best, x) <= 0.4 else None
    want = {(name[e["from"]], name[e["to"]]): e.get("style") == "link" for e in p.get("edges", [])
            if e.get("from") in name and e.get("to") in name}
    got = {(find(a.get("from", "")), find(a.get("to", ""))) for a in arrows if isinstance(a, dict)}
    got = {g for g in got if None not in g}
    ok, missing, turned = 0, [], []
    for (a, b), either in want.items():
        if (a, b) in got or (either and (b, a) in got):
            ok += 1
        elif (b, a) in got and (b, a) not in want:
            turned.append([a, b])
        else:
            missing.append([a, b])
    extra = [list(g) for g in sorted(got) if g not in want and (g[1], g[0]) not in want]
    total = len(want) + len(extra)
    return {"arrows_right": ok, "arrows_wanted": len(want), "arrows_missing": missing, "arrows_turned": turned, "arrows_extra": extra,
            "meaning": ok / total if total else None}


def _compare_bars(p, bars):
    """Bar lengths against the values, on a linear scale only."""
    items = [i for i in p.get("items", []) if isinstance(i.get("value"), (int, float))]
    top = max((i["value"] for i in items), default=0)
    if p.get("scale") == "log" or top <= 0:
        return {}
    bad, ok = [], 0
    spare = max(0, len(bars) - len(items))
    for i in items:
        near = [b for b in bars if isinstance(b, dict) and isinstance(b.get("length"), (int, float)) and distance(b.get("label", ""), i["label"]) <= CLOSE]
        if near and any(abs(b["length"] - 100 * i["value"] / top) <= 15 for b in near):
            ok += 1
        else:
            bad.append(i["label"])
    return {"bars_wrong": bad, "bars_spare": spare, "meaning": ok / (len(items) + spare)}


def _concept(p, r, texts):
    if p.get("redraw"):         # the wanted labels are not listed, so the reverse is checked: is each text in the description?
        pool = norm(p.get("scene", ""))
        words = set(pool.split())
        odd = [t for t in texts if norm(t) not in pool and not all(w in words for w in norm(t).split())]
        return {"extra": odd, "text": 1 - len(odd) / len(texts) if texts else 1.0, "meaning": None}
    parts, seen = p.get("parts", []), {}
    for x in r.get("parts") if isinstance(r.get("parts"), list) else []:
        if isinstance(x, dict) and type(x.get("no")) is int and 1 <= x["no"] <= len(parts) and x.get("seen") is True:
            xy = [x.get("x"), x.get("y")]
            seen[x["no"]] = [int(v) for v in xy] if all(isinstance(v, (int, float)) and 0 <= v <= 1000 for v in xy) else None
    return {"extra": texts, "text": 0.0 if texts else 1.0, "parts_missing": [x["name"] for i, x in enumerate(parts, 1) if i not in seen],
            "parts_wanted": len(parts), "points": {str(k): v for k, v in seen.items() if v}, "meaning": len(seen) / len(parts) if parts else None}


def review(panel, reader, image, mime="image/png"):
    """Read one picture back and compare. `reader` is from llm.make_reader. Raises LLMError or ValueError when it cannot be read."""
    t = panel.get("type")
    kind = t if t in ("flow", "bars") else "concept" if t == "concept" and not panel.get("redraw") else "plain"
    ask = f"Inspect this picture. Return ONE JSON object:\n{DOCS[kind]}"
    if kind == "concept":
        ask += "\n\nParts:\n" + ("\n".join(f"{i}. {x['name']}" + (f" ({x['function']})" if x.get("function") else "")
                                          for i, x in enumerate(panel.get("parts", []), 1)) or "none, return []")
    r = parse_json(reader(SYSTEM, ask, image, mime))
    if not isinstance(r, dict) or not isinstance(r.get("texts"), list):
        raise ValueError("The picture could not be read back.")
    texts = [" ".join(str(x).split()) for x in r["texts"] if str(x).strip()][:80]
    listed = lambda k: r[k] if isinstance(r.get(k), list) else []
    if t == "concept":
        out = _concept(panel, r, texts)
    else:
        out = _compare_labels(labels(panel), texts)
        out.update(_compare_arrows(panel, listed("arrows")) if t == "flow" else _compare_bars(panel, listed("bars")) if t == "bars" else {})
    out["faults"] = [" ".join(str(x).split())[:160] for x in listed("faults")[:4]]
    m = out.get("meaning")
    if t == "steps":    # the numbers on the cards
        out["extra"] = [x for x in out["extra"] if not re.fullmatch(r"(?:step )?\d{1,2}\.?", norm(x))]
    if t == "bars":     # the numbers on an axis were not asked for, but belong there
        out["extra"] = [x for x in out["extra"] if not re.fullmatch(r"[\d.,%]+", norm(x))]
    out["score"] = max(0, round(100 * (out["text"] if m is None else 0.5 * out["text"] + 0.5 * m)) - min(20, 4 * len(out["extra"])) * (t != "concept"))
    out["clean"] = not any(out.get(k) for k in ("wrong", "missing", "extra", "arrows_missing", "arrows_turned", "arrows_extra",
                                                "bars_wrong", "bars_spare", "parts_missing"))
    return out


def findings(p, r):
    """The review in plain sentences: (headline, [details])."""
    q = lambda x: f"\u201c{x}\u201d"
    some = lambda xs: ", ".join(q(x) for x in xs[:8]) + (f" and {len(xs) - 8} more" if len(xs) > 8 else "")
    out = [f"Misspelled: {q(w['got'])} should be {q(w['want'])}" for w in r.get("wrong", [])[:8]]
    if r.get("missing"):
        out.append(f"Missing or unreadable: {some(r['missing'])}")
    if r.get("extra"):
        out.append((f"Lettering that is not in the description: " if p.get("redraw") else "Lettering that does not belong: ") + some(r["extra"]))
    out += [f"Arrow points the wrong way: it should go from {q(a)} to {q(b)}" for a, b in r.get("arrows_turned", [])[:5]]
    out += [f"Arrow not found: {q(a)} to {q(b)}" for a, b in r.get("arrows_missing", [])[:5]]
    out += [f"Arrow that was not asked for: {q(a)} to {q(b)}" for a, b in r.get("arrows_extra", [])[:5]]
    if r.get("bars_wrong"):
        out.append(f"Bar length does not fit the value: {some(r['bars_wrong'])}")
    if r.get("bars_spare"):
        out.append(f"{r['bars_spare']} more bar(s) than there are values")
    if r.get("parts_missing"):
        out.append(f"Parts not visible: {some(r['parts_missing'])}")
    out += [f"Also noticed: {x}" for x in r.get("faults", [])]
    head = []
    if "wanted" in r:
        head.append(f"{r['right']} of {r['wanted']} labels correct")
    if r.get("arrows_wanted"):
        head.append(f"{r['arrows_right']} of {r['arrows_wanted']} arrows correct")
    if r.get("parts_wanted"):
        head.append(f"{r['parts_wanted'] - len(r['parts_missing'])} of {r['parts_wanted']} parts visible")
    return ", ".join(head) or ("no fault found" if r.get("clean") else "see below"), out


def corrections(p, r):
    """What the next prompt should stress. FLUX.2 has no negative prompts, so everything says what to draw."""
    q = lambda x: '"' + str(x).replace('"', "'") + '"'
    out = [f"The label {q(x)} is large, sharp and spelled exactly so." for x in [w["want"] for w in r.get("wrong", [])] + r.get("missing", [])][:8]
    out += [f"One clear arrow starts at {q(a)} and its arrowhead touches {q(b)}." for a, b in (r.get("arrows_turned", []) + r.get("arrows_missing", []))[:6]]
    if r.get("arrows_extra"):
        out.append("The listed arrows are the only connections.")
    if r.get("bars_wrong") or r.get("bars_spare"):
        out.append(f"There are exactly {len(p.get('items', []))} bars. Each bar's length is exactly proportional to its value.")
    if r.get("extra"):
        out.append("Every surface is plain and unmarked." if p.get("type") == "concept" and not p.get("redraw") else "The quoted labels are the only lettering.")
    out += [f"The {x} is clearly visible." for x in r.get("parts_missing", [])[:6]]
    if r.get("faults"):
        out.append("Everything sits fully inside the frame with a wide margin, each label has clear space around it, and every line joins two things.")
    return " ".join(out)
