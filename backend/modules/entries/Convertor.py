from typing import List, Optional
import csv


class Convertor:

    @staticmethod
    def extract_text(initial_file: str) -> Optional[List[str]]:
        try:
            with open(initial_file, 'r') as txt_file:
                print(f"Attempting to open: {initial_file}")
                return txt_file.readlines()

        except FileNotFoundError:
            print(f"Error: The file '{initial_file}' was not found.")
            return None

        except IOError:
            print(f"Error: Unable to read the file '{initial_file}'.")
            return None

    @staticmethod
    def pars_line(lines: List[str]) -> List[List[str]]:
        word_list = []

        if lines is None:
            return word_list

        for line in lines:
            stripped_line = line.strip()

            if not stripped_line:
                continue

            words = stripped_line.split()
            word_list.append(words)

        return word_list

    @staticmethod
    def extract_wp(words: List[List[str]]) -> List[List[str]]:
        mission_items = []

        for word in words:
            # Skip header
            if not word:
                continue

            if word[0] == "QGC":
                continue

            # Mission Planner WPL 110 has 12 columns
            if len(word) < 12:
                continue

            # Keep the COMPLETE mission item
            mission_items.append([
                word[0],   # seq
                word[1],   # current
                word[2],   # frame
                word[3],   # command
                word[4],   # param1
                word[5],   # param2
                word[6],   # param3
                word[7],   # param4
                word[8],   # lat
                word[9],   # lon
                word[10],  # alt
                word[11]   # autocontinue
            ])

        return mission_items

    def convert_to_csv(self, initial_file: str, target_file: str):
        text_data = self.extract_text(initial_file)

        if text_data is None:
            return False

        word_list = self.pars_line(text_data)
        mission_list = self.extract_wp(word_list)

        with open(target_file, mode="w", newline="") as file:
            writer = csv.writer(file)

            writer.writerow([
                "seq",
                "current",
                "frame",
                "command",
                "param1",
                "param2",
                "param3",
                "param4",
                "lat",
                "lon",
                "alt",
                "autocontinue"
            ])

            writer.writerows(mission_list)

        return True