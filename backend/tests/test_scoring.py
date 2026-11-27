import pytest
from app.services.scoring import (
    SuitabilityCalculator,
    calculate_solar_score,
    calculate_area_score,
    calculate_grid_score,
    calculate_slope_score,
    calculate_infrastructure_score,
    classify_score,
    validate_weights,
)


def test_solar_score_boundaries():
    assert calculate_solar_score(6.2) == 100.0
    assert calculate_solar_score(5.5) == 100.0
    assert calculate_solar_score(4.5) == 60.0
    assert calculate_solar_score(3.0) == 0.0
    assert calculate_solar_score(2.8) == 0.0


def test_area_score_boundaries():
    assert calculate_area_score(95000) == 100.0
    assert calculate_area_score(50000) == 100.0
    assert calculate_area_score(25000) == 44.44
    assert calculate_area_score(5000) == 0.0
    assert calculate_area_score(4500) == 0.0


def test_grid_score_boundaries():
    assert calculate_grid_score(0.5) == 100.0
    assert calculate_grid_score(1.0) == 100.0
    assert calculate_grid_score(8.0) == 63.16
    assert calculate_grid_score(20.0) == 0.0
    assert calculate_grid_score(25.0) == 0.0


def test_slope_score_piecewise():
    assert calculate_slope_score(2.5) == 100.0
    assert calculate_slope_score(5.0) == 100.0
    assert calculate_slope_score(8.0) == 85.0
    assert calculate_slope_score(15.0) == 50.0
    assert calculate_slope_score(18.0) == 20.0
    assert calculate_slope_score(20.0) == 0.0
    assert calculate_slope_score(25.0) == 0.0


def test_infrastructure_score_boundaries():
    assert calculate_infrastructure_score(0.2) == 100.0
    assert calculate_infrastructure_score(0.5) == 100.0
    assert calculate_infrastructure_score(1.5) == 77.78
    assert calculate_infrastructure_score(5.0) == 0.0
    assert calculate_infrastructure_score(6.0) == 0.0


def test_sulur_airbase_full_calculation():
    calc = SuitabilityCalculator()
    total, breakdown = calc.calculate(
        {
            "solar_irradiance_kwh": 6.2,
            "area_sqm": 95000,
            "grid_distance_km": 0.5,
            "slope_degrees": 0.8,
            "road_distance_km": 0.2,
        }
    )
    assert total == 100.0
    assert all(v == 100.0 for v in breakdown.values())
    assert classify_score(total) == "Excellent"


def test_custom_weights_validation():
    assert validate_weights(
        {"solar": 0.5, "area": 0.2, "grid": 0.15, "slope": 0.1, "infrastructure": 0.05}
    )
    with pytest.raises(ValueError):
        validate_weights(
            {"solar": 0.6, "area": 0.2, "grid": 0.2, "slope": 0.1, "infrastructure": 0.05}
        )
    with pytest.raises(ValueError):
        validate_weights(
            {"solar": -0.1, "area": 0.5, "grid": 0.3, "slope": 0.2, "infrastructure": 0.1}
        )
