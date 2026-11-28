
from backend.modules.utils import (
    calc_drop_loc,
    get_bearing_2_points,
    new_waypoint,
)
from backend.modules.utils.payload_alg import (
    get_payload_approach_bearing,
    create_straight_line_approach_simple,
)
from backend.modules.Uav import Uav
from backend.modules.survey import generateSurveyFromList, Camera


def mission1(
    original_mission: list[list[float]],
    payload_pos: list[float],
    fence_list: list[list[float]],
    survey_grid: list[list[float]],
    camera: Camera,
    uav: Uav,
) -> bool:

    if len(original_mission) < 2:
        raise ValueError("original_mission needs at least 2 waypoints")

    if len(payload_pos) < 2:
        raise ValueError("Invalid payload position")

    # ==========================================
    # 1. Add original mission waypoints
    # ==========================================

    uav.add_mission_waypoints(original_mission)

    last_wp = original_mission[-1]

    # ==========================================
    # 2. Calculate payload drop offset
    # ==========================================

    drop_offset = calc_drop_loc(
        uav.config_data["aircraftAltitude"],
        uav.config_data["aircraftVelocity"],
        uav.config_data["windSpeed"],
        uav.config_data["windBearing"],
    )

    print("[mission1] Payload position:", payload_pos)
    print("[mission1] Drop offset:", drop_offset, "m")

    # ==========================================
    # 3. Determine approach bearing from fence
    # ==========================================
    # Uses the fence bounding rectangle to pick a cardinal
    # bearing (0/90/180/270) that keeps the straight-line
    # approach waypoints inside the fence.

    approach_bearing = get_payload_approach_bearing(
        fence_list, payload_pos,
    )

    print(f"[mission1] Approach bearing: {approach_bearing}°")

    # ==========================================
    # 4. Calculate drop waypoint
    # ==========================================
    # The drop waypoint is where the UAV releases the payload.
    # It sits drop_offset metres BEHIND the payload target
    # (opposite the approach bearing), so the payload's forward
    # momentum carries it to the target.

    drop_wp_lat, drop_wp_lon = new_waypoint(
        payload_pos[0],
        payload_pos[1],
        drop_offset,
        (approach_bearing + 180) % 360,
    )

    print(f"[mission1] Drop waypoint: [{drop_wp_lat:.8f}, {drop_wp_lon:.8f}]")

    # ==========================================
    # 5. Generate straight-line approach waypoints
    # ==========================================
    # These waypoints are placed BEFORE the drop waypoint,
    # along the approach bearing, so the UAV lines up on a
    # straight path before releasing the payload.

    aircraft_alt = float(uav.config_data["aircraftAltitude"])
    survey_alt = float(uav.config_data["survey_alt"])

    approach_waypoints = create_straight_line_approach_simple(
        target_point=[drop_wp_lat, drop_wp_lon],
        approach_bearing=approach_bearing,
        total_distance=drop_offset * 2,
        num_points=5,
        uav_altitude=aircraft_alt,
    )

    print(
        f"[mission1] Adding {len(approach_waypoints)} "
        f"straight-line approach waypoints"
    )

    uav.add_mission_waypoints(approach_waypoints)

    # ==========================================
    # 6. Add drop waypoint
    # ==========================================

    uav.add_mission_waypoints([
        [float(drop_wp_lat), float(drop_wp_lon), survey_alt]
    ])

    print("[mission1] Drop waypoint added.")

    # ==========================================
    # 7. Add servo release sequence
    # ==========================================

    uav.add_servo_dropping_wps()

    # ==========================================
    # 8. Add original payload target
    # ==========================================

    uav.add_mission_waypoints([
        [
            float(payload_pos[0]),
            float(payload_pos[1]),
            100.0,
        ]
    ])

    print("[mission1] Original payload target added.")

    # ==========================================
    # 8b. Add straight-line exit waypoints
    # ==========================================
    # Continue straight along approach_bearing past the payload
    # so the UAV does not bank/curve immediately on release.

    num_exit_points = 3
    exit_waypoints = []
    for i in range(1, num_exit_points + 1):
        exit_dist = drop_offset * i / num_exit_points
        exit_lat, exit_lon = new_waypoint(
            payload_pos[0],
            payload_pos[1],
            exit_dist,
            approach_bearing,
        )
        exit_waypoints.append([
            float(exit_lat),
            float(exit_lon),
            survey_alt,
        ])

    uav.add_mission_waypoints(exit_waypoints)
    print(f"[mission1] Added {len(exit_waypoints)} straight-line exit waypoints.")

    # ==========================================
    # 9. Generate survey waypoints
    # ==========================================

    print("\n[DEBUG] Survey grid length:", len(survey_grid))
    print("[DEBUG] Survey grid:", survey_grid)

    search_wps = generateSurveyFromList(
        survey_grid,
        camera.spacing,
        [last_wp[0], last_wp[1]],
    )

    uav.add_mission_waypoints(search_wps)

    # ==========================================
    # 10. Complete mission diagnostics
    # ==========================================

    print("\n========== COMPLETE MISSION CHECK ==========")

    print("Original mission count:", len(original_mission))
    print("Approach bearing:", approach_bearing)
    print("Drop offset:", drop_offset, "m")
    print("Waypoint loader count:", uav.wp_loader.count())

    for i in range(uav.wp_loader.count()):

        wp = uav.wp_loader.wp(i)

        print(
            f"WP #{i}: "
            f"command={wp.command}, "
            f"lat={wp.x:.8f}, "
            f"lon={wp.y:.8f}, "
            f"alt={wp.z:.2f}"
        )

    print("============================================\n")

    print("[mission1] Mission generation completed.", flush=True)

    return True
