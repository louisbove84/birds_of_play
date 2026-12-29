FROM python:3.13-slim@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /work

FROM base AS builder
COPY pyproject.toml .
COPY video/*.py video/
ARG VERSION=0.0.dev0
RUN SETUPTOOLS_SCM_PRETEND_VERSION_FOR_BIRDS_OF_PLAY_VIDEO="$VERSION" \
    python -m pip wheel --no-cache-dir --no-deps --wheel-dir /dist .

FROM base AS installed
COPY --from=builder /dist/ /opt/wheels/
RUN python -m pip install --no-cache-dir --only-binary=:all: /opt/wheels/*.whl && python -m pip check
USER 65532:65532
CMD ["python", "-I", "-m", "video.detect", "--help"]

# CI mounts the public fixtures, test code and review GIF at run time.
FROM installed AS test
USER root
RUN set -- /opt/wheels/*.whl && python -m pip install --no-cache-dir --only-binary=:all: "${1}[dev]"
COPY --from=builder /work/pyproject.toml .
COPY video/*.py video/
USER 65532:65532

FROM installed AS runtime
LABEL org.opencontainers.image.source="https://github.com/louisbove84/birds_of_play"
# Drop the installer and its bundled libraries after checking dependencies.
USER root
RUN python -m pip uninstall -y pip && rm -rf /usr/local/lib/python3.13/ensurepip
USER 65532:65532
