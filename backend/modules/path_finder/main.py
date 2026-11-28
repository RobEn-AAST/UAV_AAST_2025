
import time
import math

from .dubins import Waypoint, calcDubinsPath, dubins_traj
from .utils import format_for_dubins, format_path_to_latlon, get_xy
from .geo_utils import latlon_to_xy
from ..config import UavConfig


def validate_waypoint(point, name):

    x, y = get_xy(point)
    psi = float(point.psi)

    if not all(math.isfinite(v) for v in (x, y, psi)):
        raise ValueError(f"Invalid {name}: {point}")

    return x, y


def get_optimum_path(
    wp1_lat_lon_brng,
    wp2_lat_lon_brng,
    wps_step_size=40,
):

    total_start = time.perf_counter()

    print(
        f"\n[PATH] Starting bearing={wp2_lat_lon_brng[2]}",
        flush=True,
    )

    if wps_step_size < 1:
        raise ValueError("wps_step_size must be >= 1")

    velocity = UavConfig.aircraft_velocity
    bank_angle = UavConfig.bank_angle

    # 1. Convert start and target coordinates.

    wp1, zone = format_for_dubins(wp1_lat_lon_brng)

    x2, y2, _ = latlon_to_xy(
        float(wp2_lat_lon_brng[0]),
        float(wp2_lat_lon_brng[1]),
        zone_number=zone,
    )

    wp2 = Waypoint(
        x2,
        y2,
        float(wp2_lat_lon_brng[2]),
    )

    start_x, start_y = validate_waypoint(wp1, "start")
    target_x, target_y = validate_waypoint(wp2, "target")

    print(f"[PATH] UTM zone: {zone}", flush=True)
    print(f"[PATH] Start XY: {start_x}, {start_y}", flush=True)
    print(f"[PATH] Target XY: {target_x}, {target_y}", flush=True)

    # 2. Calculate Dubins path.

    start = time.perf_counter()

    param = calcDubinsPath(
        wp1,
        wp2,
        velocity,
        bank_angle,
    )

    print(
        f"[PATH] Dubins calculation: "
        f"{time.perf_counter() - start:.3f}s",
        flush=True,
    )

    if param is None:
        print("[PATH] No valid Dubins path.", flush=True)
        return []

    # 3. Generate trajectory.

    start = time.perf_counter()

    path_xy = dubins_traj(param, 20)

    if path_xy is None or len(path_xy) == 0:
        print("[PATH] Empty trajectory.", flush=True)
        return []

    print(
        f"[PATH] Generated {len(path_xy)} trajectory points.",
        flush=True,
    )

    # 4. Validate every trajectory point.

    for i, point in enumerate(path_xy):

        x, y = get_xy(point)

        if not math.isfinite(x) or not math.isfinite(y):
            raise ValueError(
                f"[PATH] Non-finite trajectory point #{i}: {point}"
            )

        # The Dubins implementation appears to use (-1, -1)
        # as an invalid-point sentinel.
        if math.isclose(x, -1.0, abs_tol=1e-9) and math.isclose(
            y, -1.0, abs_tol=1e-9
        ):
            raise ValueError(
                f"[PATH] Dubins generated invalid sentinel at point "
                f"#{i}: (-1, -1). The Dubins trajectory failed."
            )

    # 5. Check trajectory endpoints.

    first_x, first_y = get_xy(path_xy[0])
    last_x, last_y = get_xy(path_xy[-1])

    print("\n========== DUBINS TRAJECTORY ==========")
    print("Expected start:", start_x, start_y)
    print("Expected target:", target_x, target_y)
    print("Actual first point:", first_x, first_y)
    print("Actual last point:", last_x, last_y)
    print("Trajectory points:", len(path_xy))
    print("=======================================\n")

    # 6. Reject trajectories that do not reach the target.
    # A tolerance of 5 metres is used for numerical sampling.

    endpoint_error = math.hypot(
        last_x - target_x,
        last_y - target_y,
    )

    if endpoint_error > 5.0:
        raise ValueError(
            f"[PATH] Dubins endpoint misses target by "
            f"{endpoint_error:.2f} metres."
        )

    # 7. Convert to GPS.

    path = format_path_to_latlon(
        path_xy,
        zone,
        wps_step_size,
    )

    # 8. Validate GPS output.

    for i, point in enumerate(path):

        lat, lon = float(point[0]), float(point[1])

        if not (
            math.isfinite(lat)
            and math.isfinite(lon)
            and -90 <= lat <= 90
            and -180 <= lon <= 180
        ):
            raise ValueError(
                f"[PATH] Invalid GPS coordinate #{i}: {point}"
            )

    print(
        f"[PATH] Finished: {len(path)} GPS points, "
        f"total={time.perf_counter() - total_start:.3f}s",
        flush=True,
    )

    if path:
        print("[PATH] First GPS point:", path[0], flush=True)
        print("[PATH] Last GPS point:", path[-1], flush=True)

    return path
