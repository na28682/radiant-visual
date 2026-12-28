"""Pages of the original PDFs, so that a figure found by its description can be seen as it was printed. Needs pypdfium2 (the `cad` extra)."""
import os
import threading


class Pages:
    def __init__(self, dirs, cache_dir):
        self.dirs = [os.path.abspath(os.path.expanduser(d)) for d in dirs]
        self.cache, self.lock, self.files = cache_dir, threading.Lock(), {}
        for root in self.dirs:
            for folder, subs, names in os.walk(root):
                if folder[len(root):].count(os.sep) >= 3:
                    subs[:] = []
                for n in names:
                    if n.lower().endswith(".pdf"):
                        self.files.setdefault(n, os.path.join(folder, n))

    def has(self, source):
        return source in self.files

    def png(self, source, page, width=1000):
        """The page as PNG bytes. `page` counts from 1. Raises KeyError when it is not available."""
        if source not in self.files or type(page) is not int or page < 1:
            raise KeyError(source)
        fp = os.path.join(self.cache, f"{source}-{page}-{width}.png")
        if not os.path.isfile(fp):
            try:
                import pypdfium2 as pdfium
            except ImportError:
                raise KeyError("pypdfium2 is not installed") from None
            with self.lock:         # PDFium is not thread-safe
                pdf = pdfium.PdfDocument(self.files[source])
                try:
                    if page > len(pdf):
                        raise KeyError(page)
                    pg = pdf[page - 1]
                    img = pg.render(scale=width / pg.get_width()).to_pil()
                finally:
                    pdf.close()
            os.makedirs(self.cache, exist_ok=True)
            img.convert("RGB").save(fp + ".tmp", "PNG")
            os.replace(fp + ".tmp", fp)
        with open(fp, "rb") as f:
            return f.read()
