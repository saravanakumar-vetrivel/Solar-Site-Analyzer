import math
from typing import Dict, List, Optional, Tuple
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.site import Site, AnalysisParameter, AnalysisResult
from app.services.scoring import (
    DEFAULT_WEIGHTS,
    PARAM_NAME_MAP,
    REVERSE_PARAM_NAME_MAP,
    SuitabilityCalculator,
    classify_score,
    estimate_capacity_mw,
)
from app.core.cache import stats_cache


def get_active_weights(db: Session) -> Dict[str, float]:
    params = (
        db.query(AnalysisParameter)
        .filter(AnalysisParameter.is_active == True)  # noqa: E712
        .all()
    )
    weights = dict(DEFAULT_WEIGHTS)
    for p in params:
        short_key = REVERSE_PARAM_NAME_MAP.get(p.parameter_name)
        if short_key:
            weights[short_key] = float(p.weight_value)
    return weights


def update_weights_and_recalculate(db: Session, new_weights: Dict[str, float]) -> int:
    calculator = SuitabilityCalculator(new_weights)

    # Persist updated weights to analysis_parameters
    for short_key, param_name in PARAM_NAME_MAP.items():
        param = (
            db.query(AnalysisParameter)
            .filter(AnalysisParameter.parameter_name == param_name)
            .first()
        )
        if param:
            param.weight_value = new_weights[short_key]
            param.is_active = True
        else:
            db.add(
                AnalysisParameter(
                    parameter_name=param_name,
                    weight_value=new_weights[short_key],
                    description=f"Weight for {short_key}",
                    is_active=True,
                )
            )

    sites = db.query(Site).all()
    snapshot = {
        "solar_weight": new_weights["solar"],
        "area_weight": new_weights["area"],
        "grid_weight": new_weights["grid"],
        "slope_weight": new_weights["slope"],
        "infra_weight": new_weights["infrastructure"],
    }

    results_to_insert = []
    for s in sites:
        total, breakdown = calculator.calculate(
            {
                "solar_irradiance_kwh": float(s.solar_irradiance_kwh),
                "area_sqm": s.area_sqm,
                "grid_distance_km": float(s.grid_distance_km),
                "slope_degrees": float(s.slope_degrees),
                "road_distance_km": float(s.road_distance_km),
            }
        )
        results_to_insert.append(
            AnalysisResult(
                site_id=s.site_id,
                solar_irradiance_score=breakdown["solar_irradiance_score"],
                area_score=breakdown["area_score"],
                grid_distance_score=breakdown["grid_distance_score"],
                slope_score=breakdown["slope_score"],
                infrastructure_score=breakdown["infrastructure_score"],
                total_suitability_score=total,
                parameters_snapshot=snapshot,
            )
        )

    db.bulk_save_objects(results_to_insert)
    db.commit()
    stats_cache.invalidate_all()
    return len(results_to_insert)


def _format_site_row(row) -> dict:
    total_score = float(row.total_suitability_score or 0.0)
    area_sqm = int(row.area_sqm)
    return {
        "site_id": int(row.site_id),
        "site_name": row.site_name,
        "latitude": float(row.latitude),
        "longitude": float(row.longitude),
        "area_sqm": area_sqm,
        "solar_irradiance_kwh": float(row.solar_irradiance_kwh),
        "grid_distance_km": float(row.grid_distance_km),
        "slope_degrees": float(row.slope_degrees),
        "road_distance_km": float(row.road_distance_km),
        "elevation_m": int(row.elevation_m),
        "land_type": row.land_type,
        "region": row.region,
        "solar_irradiance_score": float(row.solar_irradiance_score or 0.0),
        "area_score": float(row.area_score or 0.0),
        "grid_distance_score": float(row.grid_distance_score or 0.0),
        "slope_score": float(row.slope_score or 0.0),
        "infrastructure_score": float(row.infrastructure_score or 0.0),
        "total_suitability_score": total_score,
        "category": classify_score(total_score),
        "estimated_capacity_mw": estimate_capacity_mw(area_sqm),
        "analysis_timestamp": row.analysis_timestamp,
    }


ALLOWED_SORT_COLUMNS = {
    "total_suitability_score",
    "solar_irradiance_kwh",
    "area_sqm",
    "grid_distance_km",
    "slope_degrees",
    "site_name",
    "site_id",
}


def query_sites_with_scores(
    db: Session,
    min_score: Optional[float] = None,
    max_score: Optional[float] = None,
    land_type: Optional[str] = None,
    region: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: str = "total_suitability_score",
    sort_order: str = "desc",
    limit: int = 100,
    offset: int = 0,
) -> Tuple[int, List[dict]]:
    if sort_by not in ALLOWED_SORT_COLUMNS:
        sort_by = "total_suitability_score"
    order_dir = "ASC" if sort_order.lower() == "asc" else "DESC"

    conditions = ["1=1"]
    params: dict = {"limit": limit, "offset": offset}

    if min_score is not None:
        conditions.append("total_suitability_score >= :min_score")
        params["min_score"] = min_score
    if max_score is not None:
        conditions.append("total_suitability_score <= :max_score")
        params["max_score"] = max_score
    if land_type:
        conditions.append("land_type = :land_type")
        params["land_type"] = land_type
    if region:
        conditions.append("region = :region")
        params["region"] = region
    if search:
        conditions.append("LOWER(site_name) LIKE :search")
        params["search"] = f"%{search.lower()}%"

    where_clause = " AND ".join(conditions)

    count_sql = text(f"SELECT COUNT(*) AS cnt FROM sites_with_scores WHERE {where_clause}")
    total = db.execute(count_sql, params).scalar() or 0

    data_sql = text(
        f"SELECT * FROM sites_with_scores WHERE {where_clause} "
        f"ORDER BY {sort_by} {order_dir}, site_id ASC LIMIT :limit OFFSET :offset"
    )
    rows = db.execute(data_sql, params).fetchall()
    return int(total), [_format_site_row(r) for r in rows]


def get_site_detail(db: Session, site_id: int) -> Optional[dict]:
    row = db.execute(
        text("SELECT * FROM sites_with_scores WHERE site_id = :site_id"),
        {"site_id": site_id},
    ).fetchone()
    if not row:
        return None

    data = _format_site_row(row)

    rank_row = db.execute(
        text(
            "SELECT COUNT(*) + 1 AS rnk FROM sites_with_scores "
            "WHERE total_suitability_score > :score"
        ),
        {"score": data["total_suitability_score"]},
    ).fetchone()
    total_sites = db.execute(text("SELECT COUNT(*) FROM sites")).scalar() or 0

    latest_result = (
        db.query(AnalysisResult)
        .filter(AnalysisResult.site_id == site_id)
        .order_by(AnalysisResult.analysis_timestamp.desc(), AnalysisResult.result_id.desc())
        .first()
    )

    data["rank"] = int(rank_row.rnk) if rank_row else 1
    data["total_sites"] = int(total_sites)
    data["parameters_snapshot"] = (
        latest_result.parameters_snapshot if latest_result else None
    )
    return data


def get_statistics(db: Session) -> dict:
    cached = stats_cache.get("statistics")
    if cached is not None:
        return cached

    rows = db.execute(
        text("SELECT * FROM sites_with_scores ORDER BY total_suitability_score DESC, site_id ASC")
    ).fetchall()
    formatted = [_format_site_row(r) for r in rows]
    total_sites = len(formatted)

    if total_sites == 0:
        return {
            "total_sites": 0,
            "avg_score": 0.0,
            "min_score": 0.0,
            "max_score": 0.0,
            "std_dev": 0.0,
            "suitable_sites_count": 0,
            "excellent_sites_count": 0,
            "total_estimated_capacity_mw": 0.0,
            "score_distribution": [],
            "land_type_breakdown": [],
            "top_sites": [],
            "active_weights": get_active_weights(db),
        }

    scores = [s["total_suitability_score"] for s in formatted]
    avg_score = sum(scores) / total_sites
    variance = sum((x - avg_score) ** 2 for x in scores) / total_sites
    std_dev = math.sqrt(variance)

    bands = [
        ("Excellent", "80 - 100", lambda x: x >= 80),
        ("Good", "60 - 79", lambda x: 60 <= x < 80),
        ("Fair", "40 - 59", lambda x: 40 <= x < 60),
        ("Poor", "20 - 39", lambda x: 20 <= x < 40),
        ("Very Poor", "0 - 19", lambda x: x < 20),
    ]
    distribution = [
        {"label": label, "range": rng, "count": sum(1 for x in scores if fn(x))}
        for label, rng, fn in bands
    ]

    land_groups: Dict[str, List[float]] = {}
    for s in formatted:
        land_groups.setdefault(s["land_type"], []).append(s["total_suitability_score"])

    land_breakdown = sorted(
        [
            {
                "land_type": lt,
                "site_count": len(vals),
                "avg_score": round(sum(vals) / len(vals), 2),
                "max_score": round(max(vals), 2),
            }
            for lt, vals in land_groups.items()
        ],
        key=lambda x: x["avg_score"],
        reverse=True,
    )

    result = {
        "total_sites": total_sites,
        "avg_score": round(avg_score, 2),
        "min_score": round(min(scores), 2),
        "max_score": round(max(scores), 2),
        "std_dev": round(std_dev, 2),
        "suitable_sites_count": sum(1 for x in scores if x >= 60.0),
        "excellent_sites_count": sum(1 for x in scores if x >= 80.0),
        "total_estimated_capacity_mw": round(
            sum(s["estimated_capacity_mw"] for s in formatted), 2
        ),
        "score_distribution": distribution,
        "land_type_breakdown": land_breakdown,
        "top_sites": formatted[:10],
        "active_weights": get_active_weights(db),
    }

    stats_cache.set("statistics", result)
    return result
