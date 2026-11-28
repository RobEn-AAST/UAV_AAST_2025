from .geo_math import new_waypoint
from geopy.distance import geodesic


def get_payload_approach_bearing(
    fence_list,
    payload_pos,
    shrink_ratio=0.95,
):
    if not fence_list:
        raise ValueError("Fence list cannot be empty")

    if len(payload_pos) < 2:
        raise ValueError("Invalid payload position")

    lats = [float(pt[0]) for pt in fence_list]
    lons = [float(pt[1]) for pt in fence_list]

    top, bottom = max(lats), min(lats)
    left, right = min(lons), max(lons)

    lat_center = (top + bottom) / 2
    lon_center = (left + right) / 2

    half_height = (top - bottom) / 2 * shrink_ratio
    half_width = (right - left) / 2 * shrink_ratio

    temp_top = lat_center + half_height
    temp_bottom = lat_center - half_height
    temp_left = lon_center - half_width
    temp_right = lon_center + half_width

    height = temp_top - temp_bottom
    width = temp_right - temp_left

    payload_lat = float(payload_pos[0])
    payload_lon = float(payload_pos[1])

    if height >= width:
        mid_lat = (temp_top + temp_bottom) / 2

        # Payload in UPPER half → approach heading NORTH (0°)
        #   → waypoints placed SOUTH of payload → toward fence center ✓
        # Payload in LOWER half → approach heading SOUTH (180°)
        #   → waypoints placed NORTH of payload → toward fence center ✓
        return 0 if payload_lat > mid_lat else 180

    mid_lon = (temp_left + temp_right) / 2

    # Payload on the LEFT → approach heading WEST (270°)
    #   → waypoints placed EAST of payload → toward fence center ✓
    # Payload on the RIGHT → approach heading EAST (90°)
    #   → waypoints placed WEST of payload → toward fence center ✓
    return 270 if payload_lon < mid_lon else 90


def create_straight_line_approach_simple(
    target_point,
    approach_bearing,
    total_distance,
    num_points=5,
    uav_altitude=80,
):
    if num_points < 1:
        raise ValueError("num_points must be at least 1")

    target_lat = float(target_point[0])
    target_lon = float(target_point[1])

    total_distance = float(total_distance)
    approach_bearing = float(approach_bearing) % 360

    if total_distance <= 0:
        raise ValueError("total_distance must be positive")

    approach_waypoints = []

    # Generate points behind the target.
    # Farthest first, nearest last.
    for i in range(num_points, 0, -1):

        distance = total_distance * i / (num_points + 1)

        lat, lon = new_waypoint(
            target_lat,
            target_lon,
            distance,
            (approach_bearing + 180) % 360,
        )

        approach_waypoints.append([
            float(lat),
            float(lon),
            float(uav_altitude),
        ])

    return approach_waypoints