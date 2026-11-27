from sqlalchemy import (
    Column,
    Integer,
    String,
    Numeric,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
    func,
)
from sqlalchemy.orm import relationship
from app.core.database import Base


class Site(Base):
    __tablename__ = "sites"

    site_id = Column(Integer, primary_key=True, autoincrement=True)
    site_name = Column(String(255), nullable=False)
    latitude = Column(Numeric(10, 7), nullable=False, index=True)
    longitude = Column(Numeric(10, 7), nullable=False, index=True)
    area_sqm = Column(Integer, nullable=False)
    solar_irradiance_kwh = Column(Numeric(4, 2), nullable=False)
    grid_distance_km = Column(Numeric(5, 2), nullable=False)
    slope_degrees = Column(Numeric(4, 2), nullable=False)
    road_distance_km = Column(Numeric(5, 2), nullable=False)
    elevation_m = Column(Integer, nullable=False)
    land_type = Column(String(50), nullable=False, index=True)
    region = Column(String(100), nullable=False, index=True)
    created_at = Column(DateTime, server_default=func.current_timestamp())
    updated_at = Column(
        DateTime,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )

    results = relationship(
        "AnalysisResult", back_populates="site", cascade="all, delete-orphan"
    )


class AnalysisParameter(Base):
    __tablename__ = "analysis_parameters"

    param_id = Column(Integer, primary_key=True, autoincrement=True)
    parameter_name = Column(String(100), nullable=False, unique=True)
    weight_value = Column(Numeric(4, 3), nullable=False)
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.current_timestamp())
    updated_at = Column(
        DateTime,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    result_id = Column(Integer, primary_key=True, autoincrement=True)
    site_id = Column(
        Integer, ForeignKey("sites.site_id", ondelete="CASCADE"), nullable=False, index=True
    )
    solar_irradiance_score = Column(Numeric(5, 2), nullable=False)
    area_score = Column(Numeric(5, 2), nullable=False)
    grid_distance_score = Column(Numeric(5, 2), nullable=False)
    slope_score = Column(Numeric(5, 2), nullable=False)
    infrastructure_score = Column(Numeric(5, 2), nullable=False)
    total_suitability_score = Column(Numeric(5, 2), nullable=False, index=True)
    analysis_timestamp = Column(
        DateTime, server_default=func.current_timestamp(), index=True
    )
    parameters_snapshot = Column(JSON)

    site = relationship("Site", back_populates="results")
