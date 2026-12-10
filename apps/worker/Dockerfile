FROM python:3.10-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev libgl1 tesseract-ocr curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

# Install from api requirements (worker shares the same dependencies)
COPY ../api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy api app and worker app
COPY ../api/app /workspace/app
COPY app /workspace/worker_app
COPY ../../ai /workspace/ai

ENV PYTHONPATH=/workspace

CMD ["python", "-m", "worker_app.main"]
