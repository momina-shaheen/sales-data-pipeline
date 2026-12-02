FROM python:3.11-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=300 --retries=10 -r requirements.txt

COPY src/ src/
COPY sql/ sql/
COPY data/ data/

# Default: scheduler (runs once at startup, then daily)
CMD ["python", "-m", "src.scheduler"]
