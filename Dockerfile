FROM ghcr.io/astral-sh/uv:python3.14-alpine

WORKDIR /app

ENV UV_SYSTEM_PYTHON=1
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --no-cache -r requirements.txt

COPY . .

EXPOSE 8080
CMD ["waitress-serve", "--listen=0.0.0.0:8080", "--threads=4", "server.app:app"]
