
Ansh Tarang Shah
Email: [Enter your email]
Video: [Enter your video link]
Run: python checker.py data

# Weather Station Data Quality Checker

## Project Overview

This project was developed for the AI Research Engineer Intern assignment at Aeron Systems.

The main objective is to identify unreliable weather measurements, GPS errors, missing records and sensor problems across a network of weather stations.

The program generates a flags.csv file containing the detected problems, supporting evidence and recommended actions.

## Technologies Used

- Python
- Pandas
- NumPy
- Matplotlib
- HTML and CSS
- Git and GitHub

## Project Structure

    ansh-shah/
    ├── checker.py
    ├── explore.py
    ├── gps_analysis.py
    ├── flags.csv
    ├── report.html
    ├── DECISIONS.md
    ├── README.md
    ├── requirements.txt
    ├── .gitignore
    ├── tests/
    │   └── generate_test_data.py
    └── ai_logs/

The original data pack is not included in this repository because it is confidential.

## Installation

Create a Python virtual environment:

    python3 -m venv .venv

Activate the environment on macOS or Linux:

    source .venv/bin/activate

Install the required libraries:

    pip install -r requirements.txt

## Expected Data Folder Structure

    data/
    ├── weather/
    │   ├── S01.csv
    │   ├── S02.csv
    │   └── ...
    ├── gps/
    │   ├── S01.nmea
    │   ├── S02.nmea
    │   └── ...
    ├── stations.csv
    └── maintenance_log.md

## How to Run

Run the following command from the project directory:

    python checker.py data

The program reads the supplied data folder and creates flags.csv in the current working directory.

The original data files are not modified.

## Checks Implemented

### 1. Missing Records

Checks whether expected ten-minute weather records are missing.

### 2. Duplicate Records

Identifies repeated records and recommends keeping only one copy.

### 3. Invalid Measurements

Detects values outside acceptable physical ranges, such as humidity above 100% or negative wind speed.

### 4. Missing Measurements

Identifies empty or non-numeric sensor readings.

### 5. Stuck Sensors

Detects sensors reporting the same value for an unusually long period.

### 6. Sudden Temperature Errors

Identifies sudden temperature changes that do not agree with nearby readings in time.

### 7. GPS Validation

Checks GPS sentence checksums and uses valid GPS readings to identify location and recording-time problems.

### 8. Clock Errors

Compares GPS time with recorded time and recommends timestamp corrections when sufficient evidence is available.

### 9. Incorrect Station Location

Compares the listed station coordinates with stable GPS coordinates.

### 10. Solar Radiation Validation

Uses approximate solar position calculations to detect suspicious sunlight readings during nighttime.

### 11. Maintenance Analysis

Uses maintenance records and comparisons with other stations to identify possible sensor problems after repairs.

### 12. Rain Gauge Problems

Identifies unusual rainfall readings that may be related to rain gauge cleaning or blockage.

## Output Format

The generated flags.csv contains seven columns:

| Column | Description |
|---|---|
| station_id | Weather station identifier |
| channel | Affected measurement |
| start_utc | Start of the problem |
| end_utc | End of the problem |
| issue | Detected problem |
| action | Recommended action |
| note | Evidence and explanation |

## Recommended Actions

- keep: The readings can be used.
- exclude: The affected readings should not be used.
- correct: The identified error should be fixed before using the readings.

## Findings

The main problems identified in the supplied dataset were:

- S01: No major problem detected.
- S02: Pressure changed after maintenance.
- S03: Temperature spikes and a stuck sensor.
- S04: Possible rain gauge blockage.
- S05: Invalid humidity and incorrect coordinates.
- S06: Incorrect recording time.
- S07: Wind speed changed after maintenance.
- S08: Missing and repeated records.

Detailed findings are available in flags.csv and report.html.

## Testing

A synthetic dataset generator is included to test the checker on a different station and time period.

Generate the test dataset:

    python tests/generate_test_data.py

Run the checker in a separate directory:

    mkdir -p tests/results
    cd tests/results
    python ../../checker.py ../sample_data

The synthetic dataset contains seven intentional problems covering missing records, duplicate records, invalid measurements, temperature spikes and stuck sensors.

## Assumptions

- Weather measurements are expected every ten minutes.
- Stations share a common observation period.
- Stable and valid GPS readings provide useful evidence for location and time corrections.
- Maintenance records provide supporting evidence but do not prove the exact cause of a sensor fault.
- Missing measurements should not be replaced with guessed values.
- Unusual weather conditions are not automatically treated as sensor errors.

## Limitations and Future Improvements

- Sensor detection uses predefined thresholds that may require adjustment for different environments.
- Calibration changes require physical confirmation.
- Local weather differences may affect comparisons between stations.
- Solar position calculations are approximate.
- Not all possible GPS and sensor failure scenarios have been tested.
- The checker does not automatically repair the original data files.
- More extensive testing on independent datasets is required.
- Sunlight-dependent temperature bias and subtle solar sensor faults require further investigation.

## Network Health Report

Open report.html in a web browser to view the station findings and recommendations for the network coordinator.

## AI Assistance

AI tools were used to assist with understanding the assignment, developing the checker, debugging, testing and improving documentation.

AI conversation records are included in the ai_logs directory.


## Video
Name: Ansh Tarang Shah
Email: atshah12318@gmail.com
Video: https://drive.google.com/file/d/1Ze0V8noVv-If2FpVNVatb5a6xA0S-5DX/view?usp=sharing
Run: python checker.py data






## Author

Ansh Tarang Shah

Master of Computer Applications (MCA)
MIT World Peace University, Pune

