FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

# Só as dependências da API: a análise e o visualizador não entram na imagem.
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt

COPY damas/ damas/
COPY api/ api/

RUN useradd --no-create-home --uid 10001 damas
USER damas

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=15s --start-period=5s --start-interval=1s \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=10)"]
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
