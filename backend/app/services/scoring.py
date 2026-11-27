from typing import Dict, Tuple

DEFAULT_WEIGHTS: Dict[str, float] = {
    "solar": 0.35,
    "area": 0.25,
    "grid": 0.20,
    "slope": 0.15,
    "infrastructure": 0.05,
}

PARAM_NAME_MAP: Dict[str, str] = {
    "solar": "solar_irradiance_weight",
    "area": "area_weight",
    "grid": "grid_distance_weight",
    "slope": "slope_weight",
    "infrastructure": "infrastructure_weight",
}

REVERSE_PARAM_NAME_MAP: Dict[str, str] = {v: k for k, v in PARAM_NAME_MAP.items()}


def calculate_solar_score(solar_irradiance_kwh: float) -> float:
    if solar_irradiance_kwh >= 5.5:
        return 100.0
    if solar_irradiance_kwh < 3.0:
        return 0.0
    return round(((solar_irradiance_kwh - 3.0) / 2.5) * 100.0, 2)


def calculate_area_score(area_sqm: float) -> float:
    if area_sqm >= 50000:
        return 100.0
    if area_sqm < 5000:
        return 0.0
    return round(((area_sqm - 5000) / 45000.0) * 100.0, 2)


def calculate_grid_score(grid_distance_km: float) -> float:
    if grid_distance_km <= 1.0:
        return 100.0
    if grid_distance_km >= 20.0:
        return 0.0
    return round(100.0 - ((grid_distance_km - 1.0) / 19.0) * 100.0, 2)


def calculate_slope_score(slope_degrees: float) -> float:
    if slope_degrees <= 5.0:
        return 100.0
    if slope_degrees > 20.0:
        return 0.0
    if slope_degrees <= 15.0:
        return round(100.0 - ((slope_degrees - 5.0) / 10.0) * 50.0, 2)
    return round(50.0 - ((slope_degrees - 15.0) / 5.0) * 50.0, 2)


def calculate_infrastructure_score(road_distance_km: float) -> float:
    if road_distance_km <= 0.5:
        return 100.0
    if road_distance_km >= 5.0:
        return 0.0
    return round(100.0 - ((road_distance_km - 0.5) / 4.5) * 100.0, 2)


def classify_score(score: float) -> str:
    if score >= 80.0:
        return "Excellent"
    if score >= 60.0:
        return "Good"
    if score >= 40.0:
        return "Fair"
    if score >= 20.0:
        return "Poor"
    return "Very Poor"


def estimate_capacity_mw(area_sqm: float) -> float:
    """1 MW solar farm requires approximately 10,000 m²."""
    return round(area_sqm / 10000.0, 2)


def validate_weights(weights: Dict[str, float]) -> bool:
    required_keys = set(DEFAULT_WEIGHTS.keys())
    if set(weights.keys()) != required_keys:
        raise ValueError(f"Weights must contain exactly keys: {sorted(required_keys)}")
    for k, v in weights.items():
        if not (0.0 <= float(v) <= 1.0):
            raise ValueError(f"Weight '{k}' must be between 0 and 1, got {v}")
    total = sum(float(v) for v in weights.values())
    if abs(total - 1.0) > 0.001:
        raise ValueError(f"Weights must sum to 1.0, got {total:.4f}")
    return True


class SuitabilityCalculator:
    def __init__(self, weights: Dict[str, float] | None = None):
        self.weights = dict(weights) if weights is not None else dict(DEFAULT_WEIGHTS)
        validate_weights(self.weights)

    def calculate(self, site_data: Dict[str, float]) -> Tuple[float, Dict[str, float]]:
        scores = {
            "solar_irradiance_score": calculate_solar_score(
                float(site_data["solar_irradiance_kwh"])
            ),
            "area_score": calculate_area_score(float(site_data["area_sqm"])),
            "grid_distance_score": calculate_grid_score(
                float(site_data["grid_distance_km"])
            ),
            "slope_score": calculate_slope_score(float(site_data["slope_degrees"])),
            "infrastructure_score": calculate_infrastructure_score(
                float(site_data["road_distance_km"])
            ),
        }

        total = (
            scores["solar_irradiance_score"] * self.weights["solar"]
            + scores["area_score"] * self.weights["area"]
            + scores["grid_distance_score"] * self.weights["grid"]
            + scores["slope_score"] * self.weights["slope"]
            + scores["infrastructure_score"] * self.weights["infrastructure"]
        )
        return round(total, 2), scores
