
import pandas as pd
import pynmea2
import math
from pathlib import Path

folder = Path("data/gps")

stations = pd.read_csv("data/stations.csv")
stations = stations.set_index("station_id")

output = Path("data/analysis")
output.mkdir(parents=True, exist_ok=True)

summary = []
issues = []

# Calculate distance between two GPS positions
def distance_m(lat1, lon1, lat2, lon2):

    return math.hypot(
        (lat2 - lat1) * 111000,
        (lon2 - lon1) * 111000 *
        math.cos(math.radians(lat1))
    )


# Process all GPS files
for file in sorted(folder.glob("*.nmea")):

    station = file.stem
    metadata = stations.loc[station]

    checksum_errors = 0
    invalid_fixes = 0
    location_errors = 0
    time_errors = 0
    parse_errors = 0

    latitudes = []
    longitudes = []
    altitudes = []

    with open(file, encoding="utf-8") as f:

        for line in f:

            try:

                # Separate logger time and GPS sentence
                logger_time, sentence = line.strip().split(",", 1)

                # Parse and validate NMEA checksum
                msg = pynmea2.parse(
                    sentence,
                    check=True
                )

                if msg.sentence_type == "RMC":

                    # A means valid GPS fix
                    if msg.status != "A":
                        invalid_fixes += 1
                        continue

                    # Extract GPS date and time
                    gps_time = pd.Timestamp(
                        msg.datetime
                    )

                    logger_time = pd.to_datetime(
                        logger_time,
                        utc=True
                    )

                    if gps_time.tzinfo is None:
                        gps_time = gps_time.tz_localize("UTC")

                    difference = (
                        logger_time - gps_time
                    ).total_seconds()

                    if abs(difference) > 5:

                        time_errors += 1

                        issues.append({
                            "station_id": station,
                            "timestamp": logger_time,
                            "issue": "GPS time mismatch",
                            "value": difference,
                            "unit": "seconds"
                        })

                elif msg.sentence_type == "GGA":

                    # Zero means invalid GPS fix
                    if int(msg.gps_qual or 0) == 0:
                        invalid_fixes += 1
                        continue

                    altitudes.append(
                        float(msg.altitude)
                    )

                else:
                    continue

                # Extract decimal coordinates
                lat = msg.latitude
                lon = msg.longitude

                latitudes.append(lat)
                longitudes.append(lon)

                # Compare with station metadata
                distance = distance_m(
                    metadata["lat"],
                    metadata["lon"],
                    lat,
                    lon
                )

                if distance > 100:

                    location_errors += 1

                    issues.append({
                        "station_id": station,
                        "timestamp": logger_time,
                        "issue": "Location mismatch",
                        "value": round(distance, 2),
                        "unit": "metres"
                    })

            except pynmea2.ChecksumError:

                checksum_errors += 1

            except (pynmea2.ParseError, ValueError, TypeError):

                parse_errors += 1

    # Store station results
    summary.append({
        "station_id": station,
        "checksum_errors": checksum_errors,
        "parse_errors": parse_errors,
        "invalid_fixes": invalid_fixes,
        "location_errors": location_errors,
        "time_errors": time_errors,
        "gps_latitude": pd.Series(latitudes).median(),
        "gps_longitude": pd.Series(longitudes).median(),
        "gps_altitude": pd.Series(altitudes).median(),
        "metadata_altitude": metadata["elevation_m"]
    })

    print("Completed:", station)


# Generate summary
summary_df = pd.DataFrame(summary)

print("\nGPS ANALYSIS SUMMARY")
print(summary_df.to_string(index=False))

summary_df.to_csv(
    output / "gps_summary.csv",
    index=False
)

# Save detailed GPS issues
pd.DataFrame(issues).to_csv(
    output / "gps_issues.csv",
    index=False
)

print("\nGPS analysis completed.")
print("Results saved in data/analysis/")
