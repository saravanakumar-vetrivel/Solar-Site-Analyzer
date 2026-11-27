# Solar Panel Site Analyzer

A full-stack spatial analysis web application built for evaluating, ranking, and visualizing potential solar panel installation sites across Tamil Nadu.

## Tech Stack
- **Backend:** Python 3.12, FastAPI, SQLAlchemy, PyMySQL, Pydantic v2, Pytest
- **Frontend:** Vue 3, Vite, Tailwind CSS, Leaflet.js, Chart.js
- **Database:** MySQL 8.0 (`database_schema.sql` with `sites_with_scores` view & stored procedures)
- **Containerization:** Docker & Docker Compose (Nginx reverse proxy for `/api`)

## Quick Start (Docker Compose — Recommended)
```bash
docker compose up --build
```
- **Web App:** http://localhost:4200
- **API Swagger Docs:** http://localhost:8000/docs

MySQL automatically initializes `database/database_schema.sql`, and the backend container runs `scripts/load_data.py` idempotently on startup to load all 50 sites from `database/solar_sites_data.csv` and compute initial suitability scores.

## Manual Local Setup

### 1. Database
```bash
mysql -u root -p < database/database_schema.sql
```

### 2. Backend
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Update DB credentials if needed
python scripts/load_data.py
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173.

## Running Unit Tests
```bash
cd backend
PYTHONPATH=. pytest -v
```

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health check |
| `GET` | `/api/sites` | List sites (`min_score`, `max_score`, `land_type`, `search`, `sort_by`, `limit`, `offset`) |
| `GET` | `/api/sites/{id}` | Detailed site info, 5-factor breakdown, rank, and estimated MW capacity |
| `POST` | `/api/analyze` | Recalculate all site scores with custom weights (`weights` must sum to 1.0) |
| `GET` | `/api/weights` | Retrieve currently active scoring weights |
| `GET` | `/api/statistics` | Portfolio KPIs, score distribution, land-type breakdown, Top 10 sites (TTL cached) |
| `GET` | `/api/export` | Download filtered results (`format=csv` or `format=json`, `min_score`, `land_type`) |
| `POST` | `/api/analyze/custom-area` | Evaluate a custom site location/parameters on the fly |
| `POST` | `/api/sites/upload` | Upload additional sites via CSV and trigger recalculation |

## Key Features Implemented
- **Interactive Spatial Map:** Color-coded Leaflet markers (Street + Esri Satellite layers), score tooltips, right-click custom site evaluation, and slide-out detail drawer with radar chart.
- **Real-Time Weight Recalculation:** Live sliders with sum validation (`100%`) that persist weights to `analysis_parameters` and record historical runs in `analysis_results`.
- **Analytics Dashboard:** KPI cards, Chart.js score distribution & land-type charts, and clickable Top 10 table.
- **Site Comparison:** Side-by-side radar chart and metric comparison table for up to 4 sites.
- **Data Export & Caching:** One-click CSV/JSON export honoring active filters, plus in-memory TTL caching invalidated automatically on recalculation.

## Known Limitations & Future Improvements
- **Spatial Indexing:** Upgrade `latitude`/`longitude` columns to MySQL `POINT` with `SPATIAL INDEX` (or PostGIS) to support polygon-contains queries and radius buffers at scale.
- **Distributed Caching:** Swap the in-memory TTL cache for Redis when running multiple Uvicorn workers.
- **Polygon Drawing:** Integrate `leaflet-draw` to compute exact geodesic area (`m²`) directly from user-drawn land parcels.
