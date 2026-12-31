FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends libpq5 && rm -rf /var/lib/apt/lists/*

COPY requirements.lock .
RUN pip install --only-binary :all: --require-hashes -r requirements.lock

COPY manage.py ./
COPY ranas_kitchen/ ./ranas_kitchen/
COPY restaurant/ ./restaurant/
COPY menu/ ./menu/
COPY tables/ ./tables/
COPY orders/ ./orders/
COPY billing/ ./billing/
COPY staff/ ./staff/
COPY offers/ ./offers/
COPY reviews/ ./reviews/
COPY static/ ./static/
COPY media/food/ ./media/food/

RUN adduser --disabled-password --gecos "" appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["sh", "-c", "python manage.py migrate && python manage.py runserver 0.0.0.0:8000"]
