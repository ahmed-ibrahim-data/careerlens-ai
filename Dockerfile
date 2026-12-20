# CareerLens AI - production image (web app + trained model + job index). small image, about 150 MB RAM at runtime.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 HOST=0.0.0.0 PORT=8000
WORKDIR /srv

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app/ app/
COPY ml/__init__.py ml/textproc.py ml/skills.py ml/
COPY ui/ ui/
COPY docs/openapi.json docs/openapi.json
COPY outputs/model_lite.npz outputs/job_index_lite.npz outputs/job_meta.json outputs/

RUN useradd --create-home appuser && chown -R appuser /srv
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os,urllib.request;urllib.request.urlopen('http://localhost:%s/api/health' % os.environ.get('PORT','8000'),timeout=4)" || exit 1

CMD ["python", "-m", "app.server"]
