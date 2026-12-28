# ============================================================
# RADIANT-Visual Dockerfile
# ============================================================
# Build:  docker build -t radiant-visual .
#
# Standard library only, so the image is a clean python:3.12-slim plus this package.
# Same conventions as Visual-Parser: keys come from a .env file (never baked into the image),
#   /env   holds .env            (or pass --env-file)
#   /data  holds the Visual-Parser output folder (01_chunks_kb.jsonl ...)  -- mount read-only
#   /out   receives the HTML pages
#
#   docker run --rm -p 8070:8070 --env-file .env -v /path/to/kb:/data:ro -v ./out:/out radiant-visual
#
# Local models: Ollama on the host is reached at http://host.docker.internal:11434 (automatic on Docker
# Desktop). On native Linux add:  --add-host=host.docker.internal:host-gateway
# ============================================================
FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY radiant_visual ./radiant_visual
COPY examples ./examples
# --build-arg EXTRAS="[langchain]" adds the LangChain pipeline (several GB with PyTorch), "[cad]" adds 3D models, "[langchain,cad]" both.
ARG EXTRAS=""
RUN pip install --no-cache-dir ".${EXTRAS}" \
    && rm -rf pyproject.toml README.md LICENSE

ENV PYTHONUNBUFFERED=1 \
    IN_DOCKER=1 \
    RADIANT_VISUAL_ENV_FILE=/env/.env \
    RADIANT_VISUAL_HOST=0.0.0.0

RUN useradd --create-home app && mkdir -p /out && chown app /out
USER app
VOLUME ["/env", "/data", "/out"]
EXPOSE 8070

ENTRYPOINT ["python", "-u", "-m", "radiant_visual"]
CMD ["chat", "--kb", "/data", "--out-dir", "/out"]
