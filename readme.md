# UAV Autonomous Mission System

An autonomous UAV mission planning and execution system developed by **RobEn – AASTMT**, designed to automate waypoint generation, payload delivery, and aerial surveying.

---

## Overview

This project focuses on developing an autonomous UAV mission system capable of processing mission inputs, generating optimized flight paths, calculating payload drop locations, and uploading complete missions to the flight controller.

The system integrates mission planning, path optimization, payload delivery calculations, geofence configuration, and survey waypoint generation into a unified workflow.

## Key Features

### 1. Mission Planning & Waypoint Generation
- Processing original mission waypoints.
- Generating additional waypoints required for mission execution.
- Organizing mission stages into a structured flight sequence.
- Preparing waypoint data for flight controller upload.

### 2. Payload Delivery System
- Calculating the payload drop location using **projectile motion equations** and the laws of physics.
- Determining the payload's free-fall time and horizontal displacement.
- Accounting for aircraft velocity and altitude to estimate the required release point.
- Generating a straight-line approach toward the calculated payload drop location.
- Integrating the payload drop waypoint into the mission.
- Controlling the payload release mechanism through servo commands.

### 3. Path Planning & Optimization
- Generating optimized paths between mission waypoints.
- Utilizing Dubins path planning for fixed-wing UAV navigation.
- Considering aircraft velocity and bank angle constraints.
- Calculating path costs to improve mission efficiency.

### 4. Survey Mission
- Generating survey grid waypoints.
- Integrating the survey stage into the overall mission sequence.
  
### 5. Geofence Management
- Processing geofence boundary coordinates.
- Preparing fence data for upload to the flight controller.
- Supporting mission operation within predefined flight boundaries.

### 6. Flight Controller Integration
- Communicating with the flight controller through MAVLink.
- Preparing and uploading mission waypoints.
- Integrating mission commands and payload servo operations.

---

## Mission Workflow

The overall mission follows this sequence:

1. **Mission Input:** Receive the original mission waypoints, payload location, geofence boundaries, and survey grid.
2. **Path Preparation:** Process the mission inputs and generate the required flight path.
3. **Payload Approach:** Generate a straight-line approach toward the calculated payload drop location.
4. **Payload Calculation:** Calculate the release waypoint using free-fall time and aircraft flight parameters.
5. **Payload Release:** Execute the payload release sequence using servo control.
6. **Survey Mission:** Continue toward the generated survey grid.
7. **Mission Upload:** Prepare and transfer the complete mission to the flight controller.

---

## Software & Technologies

- **Python** – Mission logic, waypoint processing, and calculations.
- **MAVLink** – Communication with the flight controller.
- **ArduPilot** – Flight control and autonomous mission execution.
- **Mission Planner** – Mission monitoring and flight controller configuration.

---

## Repository Structure

The main mission implementation is organized around the backend components.

```text
UAV_Mission_Upload/
│
├── backend/
│   ├── main.py
│   └── ...
│
├── config_migrator.py
│
└── README.md
```

*Note: This is a simplified overview of the main components, not an exhaustive file listing.*

### Main Components

| Component | Responsibility |
|---|---|
| `backend/main.py` | Main mission execution and integration |
| `config_migrator.py` | 	Migrates existing configuration and prepares the local environment |
| Mission processing | Waypoint preparation and sequencing |
| Payload handling | Drop location calculations and release sequence |
| Survey processing | Survey grid waypoint integration |

---

## Getting Started

### Prerequisites

- Python 3.x
- ArduPilot-compatible flight controller
- MAVLink communication connection
- Mission Planner (for monitoring and configuration)

### Installation

Clone the repository:

```bash
git clone https://github.com/RobEn-AAST/UAV_Mission_Upload.git
```

Navigate to the project directory:

```bash
cd UAV_Mission_Upload
```

Create and activate a virtual environment:

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

Linux:

```bash
source venv/bin/activate
```

Install the project dependencies

### Running the Project

Follow these steps to prepare and run the UAV mission system.

### Step 1: Configure the Project

Before running the application, execute the configuration migrator:

```bash
python config_migrator.py
```

This step:
- Automatically detects the project root.
- Updates file paths according to the current operating system and environment.
- Backs up existing configuration.
- Checks for required CSV files and creates missing templates.
- Optionally allows testing and interactive configuration.

### Step 2: Run the Application

Launch the main application:

```bash
cd backend
python main.py
```

### Step 3: Select the Communication Method

The terminal prompts you to choose how the UAV will communicate with the system:

```text
Choose the way of communication:

Connection 1 is '172.26.16.1:14550' for local host
Connection 2 is for network sharing
Connection 3 is for telemetry system

Enter connection number:
```

Choose one of the following:

| Option | Communication Method | Configuration |
|---|---|---|
| `1` | Localhost / Simulation | `sim_connection_string` |
| `2` | Network Sharing | `Local_connection_string` |
| `3` | Telemetry System | `telem_link` |

Enter the corresponding number to select the communication method.

### Step 4: Select the Input File Format

Next, choose the format of your mission input files:

```text
Do you have ready csv files or you want to convert .waypoints to csv?

Enter 1 if you have ready csv file
Enter 2 if you want me to convert .waypoint files
Enter 3 for .pdf file

Enter the option number:
```

**Option 1 – Ready CSV Files**

Select `1` if your waypoint, fence, payload, and survey data are already available in CSV format.

The system will use the configured CSV files directly.

**Option 2 – Convert .waypoints Files**

Select `2` to convert Mission Planner `.waypoints` files into CSV format.

The system first converts the obstacle waypoint file, then asks which additional files should be converted.

```text
Enter 1111 to convert waypoint, fence, payload and survey files.

For any file you don't want to convert, use '0'.

For example, '1010' will convert the waypoint and payload
files while leaving the fence and survey files unchanged.

Enter the option number:
```

The four digits correspond to:

| Position | File | `1` | `0` |
|---|---|---|---|
| 1st | Mission Waypoints | Convert | Skip |
| 2nd | Fence | Convert | Skip |
| 3rd | Payload | Convert | Skip |
| 4th | Survey | Convert | Skip |

Examples:

- `1111` – Convert all four files.
- `1000` – Convert mission waypoints only.
- `1010` – Convert mission waypoints and payload.
- `0101` – Convert fence and survey.
- `0000` – Skip all four conversions.

**Option 3 – PDF Input**

Select `3` to process a PDF mission file using the PDF conversion module.

### Step 5: Select the Mission

If no mission number has already been provided, the system prompts:

```text
Enter mission number:
```

Enter the desired mission number to proceed with the corresponding mission.

### Step 6: Mission Processing and Upload

After completing the required selections, the system proceeds with the mission workflow, including:

- Reading and processing mission inputs.
- Preparing waypoint lists.
- Processing fence, payload, and survey data.
- Generating the required flight path.
- Calculating the payload drop location using projectile motion equations.
- Generating the straight-line approach toward the payload drop point.
- Preparing the mission for flight controller upload.

