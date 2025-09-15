FROM python:3.10-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/models_cache \
    TRANSFORMERS_CACHE=/models_cache \
    WHISPER_CACHE_DIR=/models_cache \
    GRADIO_SERVER_NAME=0.0.0.0

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY . /app

RUN pip install --upgrade pip setuptools wheel \
    && pip install -r requirements.txt \
    && pip install numpy==2.2.6

EXPOSE 8000 7860

CMD sh -c "uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload & python ui.py"


