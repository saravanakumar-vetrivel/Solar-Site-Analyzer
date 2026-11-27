import csv
import io
import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.site import Site
from app.schemas.site import (
    AnalyzeRequest,
    CustomAreaRequest,
    CustomAreaResponse,
    ScoreBreakdown,
    SiteDetail,
    SiteListResponse,
    StatisticsResponse,
)
from app.services.analysis_service import (
    get_active_weights,
    get_site_detail,
    get_statistics,
    query_sites_with_scores,
    update_weights_and_recalculate,
)
from app.services.scoring import (
    SuitabilityCalculator,
    classify_score,
    estimate_capacity_mw,
)

router = APIRouter(prefix="/api", tags=["Solar Site Analysis"])


@router.get("/health")
def health_check():
    return {"status": "ok", "service": "solar-site-analyzer"}


@router.get("/weights")
def get_weights(db: Session = Depends(get_db)):
    return {"weights": get_active_weights(db)}


@router.get("/sites", response_model=SiteListResponse)
def list_sites(
    min_score: Optional[float] = Query(default=None, ge=0, le=100),
    max_score: Optional[float] = Query(default=None, ge=0, le=100),
    land_type: Optional[str] = Query(default=None),
    region: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    sort_by: str = Query(default="total_suitability_score"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc|ASC|DESC)$"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    total, items = query_sites_with_scores(
        db=db,
        min_score=min_score,
        max_score=max_score,
        land_type=land_type,
        region=region,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        limit=limit,
        offset=offset,
    )
    return {"total": total, "limit": limit, "offset": offset, "items": items}


@router.get("/sites/{site_id}", response_model=SiteDetail)
def read_site(site_id: int, db: Session = Depends(get_db)):
    site = get_site_detail(db, site_id)
    if not site:
        raise HTTPException(status_code=404, detail=f"Site {site_id} not found")
    return site


@router.post("/analyze")
def analyze_sites(payload: AnalyzeRequest, db: Session = Depends(get_db)):
    weights_dict = payload.weights.model_dump()
    updated_count = update_weights_and_recalculate(db, weights_dict)
    stats = get_statistics(db)
    return {
        "message": f"Recalculated suitability scores for {updated_count} sites",
        "weights": weights_dict,
        "avg_score": stats["avg_score"],
        "top_site": stats["top_sites"][0] if stats["top_sites"] else None,
    }


@router.post("/analyze/custom-area", response_model=CustomAreaResponse)
def analyze_custom_area(payload: CustomAreaRequest, db: Session = Depends(get_db)):
    weights = get_active_weights(db)
    calculator = SuitabilityCalculator(weights)
    total, breakdown = calculator.calculate(payload.model_dump())
    return CustomAreaResponse(
        site_name=payload.site_name,
        latitude=payload.latitude,
        longitude=payload.longitude,
        estimated_capacity_mw=estimate_capacity_mw(payload.area_sqm),
        category=classify_score(total),
        scores=ScoreBreakdown(total_suitability_score=total, **breakdown),
        weights_used=weights,
    )


@router.get("/statistics", response_model=StatisticsResponse)
def read_statistics(db: Session = Depends(get_db)):
    return get_statistics(db)


@router.get("/export")
def export_sites(
    format: str = Query(default="csv", pattern="^(csv|json)$"),
    min_score: Optional[float] = Query(default=None, ge=0, le=100),
    max_score: Optional[float] = Query(default=None, ge=0, le=100),
    land_type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    _, items = query_sites_with_scores(
        db=db,
        min_score=min_score,
        max_score=max_score,
        land_type=land_type,
        limit=1000,
        offset=0,
    )

    if format == "json":
        payload = json.dumps(items, default=str, indent=2)
        return StreamingResponse(
            io.BytesIO(payload.encode("utf-8")),
            media_type="application/json",
            headers={
                "Content-Disposition": "attachment; filename=solar_sites_analysis.json"
            },
        )

    output = io.StringIO()
    if items:
        fieldnames = list(items[0].keys())
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for row in items:
            writer.writerow(row)
    else:
        output.write("No matching sites found\n")

    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=solar_sites_analysis.csv"},
    )


@router.post("/sites/upload")
async def upload_sites_csv(
    file: UploadFile = File(...), db: Session = Depends(get_db)
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    content = (await file.read()).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(content))
    required = {
        "site_name",
        "latitude",
        "longitude",
        "area_sqm",
        "solar_irradiance_kwh",
        "grid_distance_km",
        "slope_degrees",
        "road_distance_km",
        "elevation_m",
        "land_type",
        "region",
    }
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        missing = sorted(required - set(reader.fieldnames or []))
        raise HTTPException(
            status_code=400, detail=f"Missing required CSV columns: {missing}"
        )

    added = 0
    for row in reader:
        db.add(
            Site(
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
        added += 1

    db.commit()
    weights = get_active_weights(db)
    update_weights_and_recalculate(db, weights)
    return {"message": f"Uploaded {added} sites and recalculated scores", "added": added}
