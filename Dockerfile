FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/
COPY assets/ assets/
COPY migrations/ migrations/
COPY data/drugs/ data/drugs/

EXPOSE 8000

CMD ["sh", "-c", "python src/download_protocols.py && python src/seed.py && exec python -m uvicorn api:app --host 0.0.0.0 --port 8000 --app-dir src"]