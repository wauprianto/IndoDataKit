"""Coordinate validation and great-circle distances, without external services."""

from math import asin, cos, isfinite, radians, sin, sqrt


def _point(lat: float, lon: float) -> tuple[float, float]:
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in (lat, lon)):
        raise ValueError("Expected finite coordinates in degrees")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180) or not (isfinite(lat) and isfinite(lon)):
        raise ValueError("Coordinates outside latitude/longitude range")
    return lat, lon


def in_indonesia_bbox(lat: float, lon: float) -> bool:
    """Coarse rectangular filter only. It includes ocean and other countries."""
    lat, lon = _point(lat, lon)
    return -11.5 <= lat <= 6.5 and 94.5 <= lon <= 141.5


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Spherical earth model, mean radius 6371.0088 km."""
    a, b = map(radians, _point(lat1, lon1))
    c, d = map(radians, _point(lat2, lon2))
    h = sin((c - a) / 2) ** 2 + cos(a) * cos(c) * sin((d - b) / 2) ** 2
    return 2 * 6371.0088 * asin(sqrt(min(1.0, h)))
