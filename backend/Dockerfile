FROM python:3.11-slim

WORKDIR /app

# Install uv for fast, deterministic dependency resolution
RUN pip install --no-cache-dir uv

COPY pyproject.toml ./
RUN uv pip install --system --no-cache .

COPY app ./app

RUN mkdir -p /app/data

# HF Spaces uses 7860 by default; Render injects $PORT
ENV PORT=7860
EXPOSE 7860

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
