
import sys
import os
import re
import csv

# Add project root to Python path
project_root = os.path.abspath(
    os.path.join(os.path.dirname(__file__), '..')
)
sys.path.insert(0, project_root)

# Project imports
from path_manager import PathManager

from backend.modules.utils import apply_obs_avoidance
from backend.modules.missions import mission1, mission2, test_mission
from backend.modules.Uav import Uav
from backend.modules.survey import camera_modules
from backend.modules.entries import (
    uav_connect,
    choose_mission,
    config_choose,
    return_wp_list,
)

from frontend.utils import autoconnect


CSV_KEYS = (
    'waypoints_file_csv',
    'fence_file_csv',
    'obs_csv',
    'payload_file_csv',
    'survey_csv',
)

WAYPOINT_KEYS = (
    'waypoints_file_waypoint',
    'fence_file_waypoint',
    'payload_file_waypoint',
    'survey_waypoints',
)


def fix_drive(path):
    """
    Fix Windows paths such as:
    C:Users\\maria\\file.txt

    Into:
    C:\\Users\\maria\\file.txt
    """

    if not isinstance(path, str):
        return path

    return re.sub(
        r'^([A-Za-z]):(?![\\/])',
        r'\1:\\',
        path,
    )


def fix_config_paths(config_data):
    """
    Correct Windows paths immediately after loading config.
    """

    for key, value in config_data.items():
        if isinstance(value, str):
            config_data[key] = fix_drive(value)

    return config_data


def check_required_files(config_data):
    """
    Verify that only the required .waypoints files exist.
    """

    print("\n========== WAYPOINT FILE PATH CHECK ==========")

    missing_files = []

    for key in WAYPOINT_KEYS:

        path = config_data.get(key)

        if not path:
            print(f"\n[MISSING CONFIG] {key} has no path")
            missing_files.append(key)
            continue

        path = os.path.normpath(path)

        print(f"\n{key}")
        print(f"Path: {path}")
        print(f"Exists: {os.path.isfile(path)}")

        if not os.path.isfile(path):
            missing_files.append(key)

    print("\n==============================================\n")

    if missing_files:
        raise FileNotFoundError(
            "The following configured waypoint files are missing:\n"
            + "\n".join(missing_files)
        )
        
def load_fence(path):
    """
    Read fence CSV and return [[lat, lon], ...].

    Skip sequence 0 because it represents the home point.
    """

    pts = []

    with open(path, newline="", encoding="utf-8-sig") as f:

        reader = csv.DictReader(f)

        for row in reader:

            if int(float(row["seq"])) == 0:
                continue

            pts.append([
                float(row["lat"]),
                float(row["lon"]),
            ])

    if len(pts) < 3:
        raise ValueError(
            f"Fence needs at least 3 corner points, "
            f"got {len(pts)} from {path}"
        )

    return pts


def load_survey_grid(path):
    """
    Read survey corner coordinates directly from CSV.
    """

    pts = []

    with open(path, newline="", encoding="utf-8-sig") as f:

        reader = csv.DictReader(f)

        for row in reader:

            if int(float(row["seq"])) == 0:
                continue

            pts.append([
                float(row["lat"]),
                float(row["lon"]),
                float(row["alt"]),
            ])

    if len(pts) != 4:
        raise ValueError(
            f"Survey grid must have exactly 4 corners, "
            f"got {len(pts)}: {pts}"
        )

    return pts


def main():

    # ==========================================
    # 1. Initialize path manager
    # ==========================================

    path_manager = PathManager()

    print("Loading configuration...")

    config_data = path_manager.load_config()

    # IMPORTANT: Fix paths immediately after loading.
    config_data = fix_config_paths(config_data)

    print(f"Project root: {path_manager.project_root}")

    print(
        "Config loaded from:",
        path_manager.get_file_path("data.json"),
    )

    # ==========================================
    # 2. Verify configured files
    # ==========================================

    check_required_files(config_data)

    # ==========================================
    # 3. Connect to UAV
    # ==========================================

    connection_string = uav_connect(config_data)

    connection_string = (
        path_manager.get_connection_string_for_platform(
            connection_string
        )
    )

    print(f"Using connection string: {connection_string}")

    config_path = path_manager.get_file_path("data.json")

    uav = Uav(connection_string, config_path)

    # ==========================================
    # 4. Configure mission
    # ==========================================

    config_choose(config_data)

    mission_index = int(choose_mission())

    # ==========================================
    # 5. Load mission waypoint data
    # ==========================================

    print("\nLoading waypoint CSV files...")

    result = return_wp_list(
        config_data['waypoints_file_csv'],
        config_data['fence_file_csv'],
        config_data['obs_csv'],
        config_data['payload_file_csv'],
        config_data['survey_csv'],
    )

    if result is None:
        raise RuntimeError(
            "return_wp_list failed; check the CSV files and error messages."
        )

    wp_list, _unused_fence, obs_list, payload_pos, _unused_survey_grid = result

    # ==========================================
    # 6. Load survey grid
    # ==========================================

    survey_grid = load_survey_grid(
        config_data["survey_csv"]
    )

    print("[DEBUG] Correct survey grid:", survey_grid)

    # ==========================================
    # 7. Load fence
    # ==========================================

    fence_list = load_fence(
        config_data['fence_file_csv']
    )

    # Close polygon
    if fence_list[0] != fence_list[-1]:
        fence_list.append(list(fence_list[0]))

    print(
        f"Fence ({len(fence_list)} points):",
        fence_list,
    )

    # ==========================================
    # 8. Prepare payload and obstacles
    # ==========================================

    payload_pos[0].pop()

    for obs in obs_list:
        obs[-1] = config_data['obs_raduies']

    # ==========================================
    # 9. Initialize camera
    # ==========================================

    camera = camera_modules["sonya6000"]

    # ==========================================
    # 10. Apply obstacle avoidance
    # ==========================================

    wp_list = apply_obs_avoidance(
        wp_list,
        obs_list,
        uav.config_data["obs_safe_dist"],
    )

    print("Last 2 mission WPs:", wp_list[-2:])
    print("Payload position:", payload_pos)
    print("Survey grid:", survey_grid)
    print(
        "Home:",
        config_data['home_lat'],
        config_data['home_long'],
    )

    # ==========================================
    # 11. Prepare UAV mission
    # ==========================================

    uav.before_mission_logic(fence_list)

    # ==========================================
    # 12. Execute selected mission
    # ==========================================

    if mission_index == 1:

        print("Executing Mission 1...")

        mission1(
            original_mission=wp_list,
            payload_pos=payload_pos[0],
            fence_list=fence_list,
            survey_grid=survey_grid,
            camera=camera,
            uav=uav,
        )

    elif mission_index == 2:

        print("Executing Mission 2...")

        repeat_count = config_data.get(
            "do_jump_repeat_count"
        )

        mission2(
            original_mission=wp_list,
            payload_pos=payload_pos[0],
            fence_list=fence_list,
            survey_grid=survey_grid,
            camera=camera,
            uav=uav,
            repeat_count=repeat_count,
        )

    elif mission_index == 3:

        print("Executing Test Mission...")

        test_mission.test_mission(
            original_mission=wp_list,
            payload_pos=payload_pos[0],
            fence_list=fence_list,
            survey_grid=survey_grid,
            camera=camera,
            uav=uav,
        )

    else:

        raise ValueError(
            f"Invalid choice: {mission_index}. "
            "Please select 1, 2 or 3."
        )

    # ==========================================
    # 13. Upload and complete mission
    # ==========================================

    uav.end_mission_logic()

    # Uncomment if needed:
    # autoconnect.start_mavproxy(connection_string)

    print("Mission completed successfully!")


if __name__ == "__main__":
    main()
