FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md ./
COPY packages ./packages
COPY backend ./backend
COPY skills ./skills

RUN pip install --no-cache-dir .

ENV REEL_FACTORY_ENV=production
ENV REEL_FACTORY_MEDIA_ROOT=/app/data/media
EXPOSE 8000

CMD ["uvicorn", "reel_factory.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
