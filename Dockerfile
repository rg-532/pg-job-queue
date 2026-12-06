FROM python:3.12-slim
WORKDIR /app

# Install UV + Dependencies only
COPY --from=ghcr.io/astral-sh/uv:0.10.0 /uv /uvx /bin/
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

# Copy source files over and install
COPY . .
RUN uv sync --locked --no-dev

# Put the venv's executables (python, uvicorn) first on PATH.
ENV PATH="/app/.venv/bin:$PATH"
