
from .geo_utils import latlon_to_xy, xy_to_latlon
from .dubins import Waypoint


def get_xy(point):
    """Extract x and y from a Waypoint, tuple, or array."""

    if hasattr(point, "x") and hasattr(point, "y"):
        return float(point.x), float(point.y)

    return float(point[0]), float(point[1])


def format_for_dubins(wp):
    if len(wp) < 3:
        raise ValueError(f"Invalid waypoint: {wp}")

    x, y, zone = latlon_to_xy(
        float(wp[0]),
        float(wp[1]),
    )

    return Waypoint(x, y, float(wp[2])), zone


def format_path_to_latlon(path_xy, zone, step_size=1):

    if step_size < 1:
        raise ValueError("step_size must be >= 1")

    path = []

    # Do not use `if path_xy`: it may be a NumPy array.
    if path_xy is None or len(path_xy) == 0:
        return path

    indices = list(range(0, len(path_xy), step_size))

    # Always include the final point.
    if indices[-1] != len(path_xy) - 1:
        indices.append(len(path_xy) - 1)

    for i in indices:
        x, y = get_xy(path_xy[i])

        lat, lon = xy_to_latlon(x, y, zone)

        path.append((float(lat), float(lon)))

    return path
