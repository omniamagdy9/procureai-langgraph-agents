FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

# installed first, so changing the code does not reinstall the packages
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

COPY . .

EXPOSE 8501
CMD ["sh", "-c", "uv run --no-sync python -m scripts.setup && uv run --no-sync streamlit run app.py --server.address=0.0.0.0"]
