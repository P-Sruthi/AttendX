"""
utils/geo_utils.py - Geo-Fencing Validation
============================================
Uses the Haversine formula to compute great-circle distance
between two GPS coordinates and validates whether a point
lies within a defined classroom boundary.
"""

import math


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Compute the distance in metres between two GPS coordinates
    using the Haversine formula.

    Args:
        lat1, lon1: Point A (e.g., student's current location)
        lat2, lon2: Point B (e.g., classroom center)

    Returns:
        Distance in metres (float)
    """
    R = 6_371_000  # Earth's radius in metres

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)

    a = (math.sin(dphi / 2) ** 2 +
         math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


def is_inside_geofence(student_lat: float,
                        student_lon: float,
                        classroom_lat: float,
                        classroom_lon: float,
                        radius_m: float) -> dict:
    """
    Determine whether the student is inside the classroom geo-fence.

    Args:
        student_lat/lon   : GPS coordinates from the student's browser
        classroom_lat/lon : Center of the defined classroom boundary
        radius_m          : Allowed radius in metres

    Returns:
        {
          "valid"    : bool    – True if inside fence
          "distance" : float   – actual distance in metres (rounded)
          "radius"   : float   – allowed radius
        }
    """
    distance = haversine_distance(student_lat, student_lon,
                                  classroom_lat, classroom_lon)

    return {
        "valid":    distance <= radius_m,
        "distance": round(distance, 2),
        "radius":   radius_m
    }
