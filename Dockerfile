# Python 3.11.18. Keep the multi-platform manifest pinned on review.
FROM python:3.11-slim@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34 AS base

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

FROM base AS build
COPY uv-dev.lock ./
RUN python -m pip install --no-cache-dir --no-compile --only-binary=:all: --require-hashes -r uv-dev.lock
COPY . .
RUN python -m hatchling build -t wheel

# For offline CLI use. Build explicitly with --target runtime.
FROM base AS runtime
COPY --from=build /app/dist/*.whl /tmp/
RUN python -m pip install --no-index --no-deps --no-compile /tmp/*.whl && rm /tmp/*.whl
USER 65532:65532
ENTRYPOINT ["python", "-I", "-m", "qisa"]
CMD ["--version"]

# Preserve the original test image and shell override as the default target.
FROM build AS dev
RUN python -m pip install --no-index --no-deps --no-compile dist/*.whl
CMD python -m ruff format --check . && \
    python -m ruff check . && \
    python -m mypy --strict src/qisa && \
    python -m pytest -ra --cov=src/qisa --cov-report=term-missing --cov-fail-under=95
