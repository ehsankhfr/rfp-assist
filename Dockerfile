FROM python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14
WORKDIR /work
COPY requirements.txt .
RUN pip install --disable-pip-version-check --no-cache-dir --require-hashes --only-binary=:all: -r requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends antiword \
    && rm -rf /var/lib/apt/lists/*
COPY --chmod=755 app/ app/
COPY --chmod=755 knowledge/ knowledge/
USER 10001:10001
ENTRYPOINT ["python", "-Bu", "-m", "app.worker"]
