FROM python:3.12-slim

WORKDIR /app

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./
COPY database/solar_sites_data.csv /data/solar_sites_data.csv

ENV CSV_PATH=/data/solar_sites_data.csv
EXPOSE 8000

CMD ["sh", "-c", "python scripts/load_data.py && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
