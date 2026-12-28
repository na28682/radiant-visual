"""Saved chat answers: one JSON record and one standalone HTML page each, so history survives a restart."""
import json
import os
import re
import threading

from . import review
from .render import page

ID = re.compile(r"[0-9a-f]{8}")


class Store:
    def __init__(self, out_dir):
        self.out_dir = out_dir
        self.dir = os.path.join(out_dir, "answers")
        os.makedirs(self.dir, exist_ok=True)
        self.lock = threading.RLock()

    def _path(self, aid):
        if not ID.fullmatch(str(aid)):
            raise KeyError(aid)
        return os.path.join(self.dir, f"{aid}.json")

    @staticmethod
    def _write(path, text):
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)

    @staticmethod
    def panel_html(rec, i):
        return page.render_panel(rec["panels"][i], f"a{rec['id']}p{i}")

    def save(self, rec):
        with self.lock:
            self._write(self._path(rec["id"]), json.dumps(rec, ensure_ascii=False))
            self._write(os.path.join(self.out_dir, f"answer-{rec['id']}.html"), page.render_answer_page(
                rec["question"], rec["title"], rec["answer"],
                [self.panel_html(rec, i) for i in range(len(rec["panels"]))], rec.get("grounding"),
                {"provider": rec.get("provider"), "model": rec.get("model")}))

    def load(self, aid):
        """Raises KeyError when there is no such answer."""
        try:
            with open(self._path(aid), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            raise KeyError(aid) from None

    def set_review(self, aid, i, review, keep_old=False):
        """Attach a picture check. With `keep_old`, the picture before the last one was better and comes back."""
        with self.lock:
            rec = self.load(aid)
            p = rec["panels"][i]
            before = p.pop("before", None)
            if keep_old and before:
                p["illustration"] = before
            elif p.get("illustration"):
                p["illustration"]["review"] = review
            self.save(rec)
            return rec

    def set_illustration(self, aid, i, illustration, style=None, keep=False):
        """Reload before saving: panels of one answer are drawn at the same time."""
        with self.lock:
            rec = self.load(aid)
            old = rec["panels"][i].pop("illustration", None)
            rec["panels"][i].pop("before", None)
            if keep and old:            # until the new picture has been checked, see set_review
                rec["panels"][i]["before"] = old
            rec["panels"][i]["illustration"] = illustration
            if style:
                rec["panels"][i]["style"] = style
            self.save(rec)
            return rec

    def recent(self, n=50):
        files = [f for f in os.listdir(self.dir) if f.endswith(".json")]
        files.sort(key=lambda f: os.path.getmtime(os.path.join(self.dir, f)), reverse=True)
        out = []
        for f in files[:n]:
            try:
                r = self.load(f[:-5])
            except KeyError:
                continue
            out.append({"id": r["id"], "question": r["question"], "created": r.get("created", 0)})
        return sorted(out, key=lambda r: r["created"], reverse=True)

    def public(self, rec):
        """What the chat window needs."""
        keep = ("id", "question", "title", "answer", "grounding", "sources", "followups", "drawable", "engine")
        return {**{k: rec.get(k) for k in keep}, "details": rec.get("details") or [], "skills": rec.get("skills") or [], "radiant": rec.get("radiant"), "page_url": f"/out/answer-{rec['id']}.html",
                "panels_html": [self.panel_html(rec, i) for i in range(len(rec["panels"]))],
                "dense": [review.too_dense(p) if p.get("type") not in ("concept", "cad", "lattice") else "" for p in rec["panels"]],
                "looks": [p.get("style") or "" for p in rec["panels"]], "drawn": [bool(p.get("illustration")) for p in rec["panels"]]}
