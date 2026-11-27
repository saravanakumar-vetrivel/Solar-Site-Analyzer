"""Idempotent CSV loader & initial suitability score calculator."""
import csv
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text
from app.core.database import SessionLocal, engine
from app.models.site import Site
from app.services.analysis_service import (
    get_active_weights,
    update_weights_and_recalculate,
)


def wait_for_db(max_retries: int = 30, delay: int = 2):
    for attempt in range(1, max_retries + 1):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("[load_data] Database connection established.")
            return
        except Exception as exc:
            print(f"[load_data] Waiting for DB ({attempt}/{max_retries}): {exc}")
            time.sleep(delay)
    raise RuntimeError("Could not connect to MySQL database.")


def load_csv(csv_path: str):
    wait_for_db()
    db = SessionLocal()
    try:
        existing_count = db.query(Site).count()
        if existing_count > 0:
            print(f"[load_data] Sites table already has {existing_count} rows. Skipping CSV insert.")
        else:
            with open(csv_path, mode="r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                sites = []
                for row in reader:
                    sites.append(
                        Site(
                            site_id=int(row["site_id"]),
                            site_name=row["site_name"].strip(),
                            latitude=float(row["latitude"]),
                            longitude=float(row["longitude"]),
                            area_sqm=int(float(row["area_sqm"])),
                            solar_irradiance_kwh=float(row["solar_irradiance_kwh"]),
                            grid_distance_km=float(row["grid_distance_km"]),
                            slope_degrees=float(row["slope_degrees"]),
                            road_distance_km=float(row["road_distance_km"]),
                            elevation_m=int(float(row["elevation_m"])),
                            land_type=row["land_type"].strip(),
                            region=row["region"].strip(),
                        )
                    )
                db.bulk_save_objects(sites)
                db.commit()
                print(f"[load_data] Inserted {len(sites)} sites from {csv_path}.")

        results_count = db.execute(text("SELECT COUNT(*) FROM analysis_results")).scalar() or 0
        if results_count == 0:
            weights = get_active_weights(db)
            scored = update_weights_and_recalculate(db, weights)
            print(f"[load_data] Calculated initial suitability scores for {scored} sites.")
        else:
            print(f"[load_data] Analysis results already populated ({results_count} rows).")
    finally:
        db.close()


if __name__ == "__main__":
    default_csv = os.environ.get(
        "CSV_PATH",
        str(Path(__file__).resolve().parents[2] / "database" / "solar_sites_data.csv"),
    )
    load_csv(default_csv)
