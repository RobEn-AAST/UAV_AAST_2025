from .Convertor import Convertor
from .pdf_reader_files import convert_pdf
import csv
from os import path


def uav_connect(My_data):
    print("choose the way of communication: ")
    print("connection 1 is '172.26.16.1:14550' for local host")
    print("connection 2 is for network sharing")
    print("connection 3 for telemetry system")
    connection_type = input("Enter connection number:  ")
    if connection_type == '1':
        connection_string=My_data['sim_connection_string']
    if connection_type == '2':
        connection_string = My_data['Local_connection_string']
    if connection_type == '3':
        connection_string = My_data['telem_link']
    return connection_string


def config_choose(My_data):
    print("\nDo you have ready csv files or you want to convert .waypoints to csv")
    print("enter 1 if you have ready csv file")
    print("enter 2 if you want to me to convert .waypoint files")
    print("enter 3 for .pdf file")

    data_type = input("Enter the option number: ")

    if data_type == "2":
        convert = Convertor()
        convert.convert_to_csv(My_data['obs_waypoints'], My_data['obs_csv'])
        print("Enter 1111 to convert waypoint, fence, payload and survey files.")
        print("For any file you don't want to convert, use '0'." \
        "For example, '1010' will convert the waypoint and payload" \
        "files while leaving the fence and survey files unchanged.")

        valid_inputs = {f"{i:04b}" for i in range(2**4)}
        while True:
            the_choice = input("Enter the option number: ")
            if the_choice in valid_inputs:
                pars_the_choice = [int(char) for char in the_choice]
                if pars_the_choice[0]== 1:
                    convert.convert_to_csv(My_data['waypoints_file_waypoint'], My_data['waypoints_file_csv'])
                if pars_the_choice[1]== 1:
                    convert.convert_to_csv(My_data['fence_file_waypoint'], My_data['fence_file_csv'])
                if pars_the_choice[2]==1:
                    convert.convert_to_csv(My_data['payload_file_waypoint'], My_data['payload_file_csv'])
                if pars_the_choice[3]==1:
                    convert.convert_to_csv(My_data['survey_waypoints'], My_data['survey_csv'])
                break
                        
                
            else:
                print("Invalid option. Please enter a valid 3-digit code (e.g., '111', '101').")

    elif data_type == "3":

        filepath = (__file__).replace(path.basename(__file__), '')
        convert_pdf(filepath + My_data['pdf_mission'])


def choose_mission(mission_index=None):
    if mission_index is not None:
        return mission_index
    return int(input("Enter mission number: "))





def return_wp_list(*config_files) -> tuple:
    results = []

    for file in config_files:
        wp_list = []

        try:
            with open(file, mode="r", newline="", encoding="utf-8-sig") as f:
                csv_reader = csv.DictReader(f)

                if not csv_reader.fieldnames:
                    raise ValueError(f"Missing CSV header in {file}")

                # Normalize column names
                columns = {
                    name.strip().lower(): name
                    for name in csv_reader.fieldnames
                }

                required = ["lat", "lon", "alt"]

                missing = [
                    col for col in required
                    if col not in columns
                ]

                if missing:
                    raise ValueError(
                        f"Missing columns {missing} in {file}. "
                        f"Found: {csv_reader.fieldnames}"
                    )

                for line_number, row in enumerate(csv_reader, start=2):
                    try:
                        # Skip Mission Planner home row (seq=0, current=1)
                        if (
                            "seq" in columns
                            and "current" in columns
                            and int(float(row[columns["seq"]])) == 0
                            and int(float(row[columns["current"]])) == 1
                        ):
                            continue

                        lat = float(row[columns["lat"]])
                        lon = float(row[columns["lon"]])
                        alt = float(row[columns["alt"]])

                        wp_list.append([lat, lon, alt])

                    except (ValueError, TypeError, KeyError) as e:
                        print(
                            f"Skipping malformed row {line_number} "
                            f"in {file}: {e}"
                        )

            results.append(wp_list)

        except FileNotFoundError:
            print(f"CSV file not found: {file}")
            return None

        except Exception as e:
            print(f"Error reading {file}: {e}")
            return None

    return tuple(results[:5])
