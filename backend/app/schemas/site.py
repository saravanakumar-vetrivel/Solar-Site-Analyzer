from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field, model_validator


class WeightsInput(BaseModel):
    solar: float = Field(..., ge=0.0, le=1.0, description="Solar irradiance weight")
    area: float = Field(..., ge=0.0, le=1.0, description="Land area weight")
    grid: float = Field(..., ge=0.0, le=1.0, description="Grid proximity weight")
    slope: float = Field(..., ge=0.0, le=1.0, description="Terrain slope weight")
    infrastructure: float = Field(
        ..., ge=0.0, le=1.0, description="Road/infrastructure proximity weight"
    )

    @model_validator(mode="after")
    def check_weights_sum(self) -> "WeightsInput":
        total = self.solar + self.area + self.grid + self.slope + self.infrastructure
        if abs(total - 1.0) > 0.001:
            raise ValueError(f"Weights must sum to 1.0 (got {total:.4f})")
        return self


class AnalyzeRequest(BaseModel):
    weights: WeightsInput


class ScoreBreakdown(BaseModel):
    solar_irradiance_score: float
    area_score: float
    grid_distance_score: float
    slope_score: float
    infrastructure_score: float
    total_suitability_score: float


class SiteSummary(BaseModel):
    site_id: int
    site_name: str
    latitude: float
    longitude: float
    area_sqm: int
    solar_irradiance_kwh: float
    grid_distance_km: float
    slope_degrees: float
    road_distance_km: float
    elevation_m: int
    land_type: str
    region: str
    solar_irradiance_score: float
    area_score: float
    grid_distance_score: float
    slope_score: float
    infrastructure_score: float
    total_suitability_score: float
    category: str
    estimated_capacity_mw: float
    analysis_timestamp: Optional[datetime] = None


class SiteDetail(SiteSummary):
    rank: int
    total_sites: int
    parameters_snapshot: Optional[Dict[str, float]] = None


class SiteListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: List[SiteSummary]


class ScoreBandStat(BaseModel):
    label: str
    range: str
    count: int


class LandTypeStat(BaseModel):
    land_type: str
    site_count: int
    avg_score: float
    max_score: float


class StatisticsResponse(BaseModel):
    total_sites: int
    avg_score: float
    min_score: float
    max_score: float
    std_dev: float
    suitable_sites_count: int
    excellent_sites_count: int
    total_estimated_capacity_mw: float
    score_distribution: List[ScoreBandStat]
    land_type_breakdown: List[LandTypeStat]
    top_sites: List[SiteSummary]
    active_weights: Dict[str, float]


class CustomAreaRequest(BaseModel):
    site_name: str = Field(default="Custom Drawn Site", max_length=255)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    area_sqm: int = Field(..., gt=0)
    solar_irradiance_kwh: float = Field(..., ge=0, le=12)
    grid_distance_km: float = Field(..., ge=0)
    slope_degrees: float = Field(..., ge=0, le=90)
    road_distance_km: float = Field(..., ge=0)
    elevation_m: int = Field(default=350)
    land_type: str = Field(default="Open Land", max_length=50)
    region: str = Field(default="Tamil Nadu", max_length=100)


class CustomAreaResponse(BaseModel):
    site_name: str
    latitude: float
    longitude: float
    estimated_capacity_mw: float
    category: str
    scores: ScoreBreakdown
    weights_used: Dict[str, float]
