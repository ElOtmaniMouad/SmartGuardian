import math

EARTH_RADIUS_M = 6371000.0


def haversine_m(lat1, lon1, lat2, lon2):
    """Distance en mètres entre deux points GPS (formule de haversine)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def is_outside(lat, lon, center_lat, center_lon, radius_m):
    """Retourne (hors_zone, distance_en_m)."""
    distance = haversine_m(lat, lon, center_lat, center_lon)
    return distance > radius_m, distance
