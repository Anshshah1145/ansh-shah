
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Folder paths
folder = Path("data/weather")
output_folder = Path("data/analysis")

# Create output folder
output_folder.mkdir(parents=True, exist_ok=True)

# Find all weather CSV files
files = sorted(folder.glob("S*.csv"))

# Store summary of all stations
summary = []

if not files:
    raise SystemExit("No CSV files found in data/weather")

# Analyse every station
for file in files:

    df = pd.read_csv(file)

    station = file.stem

    # Convert timestamp into datetime
    df["timestamp_utc"] = pd.to_datetime(
        df["timestamp_utc"],
        errors="coerce",
        utc=True
    )

    print("\n" + "=" * 60)
    print("STATION:", station)
    print("=" * 60)

    # Basic information
    print("Total rows:", len(df))
    print("Total columns:", len(df.columns))
    print("Start date:", df["timestamp_utc"].min())
    print("End date:", df["timestamp_utc"].max())

    # Missing values
    print("\nMissing values:")
    print(df.isnull().sum())

    # Duplicate records
    duplicate_rows = df.duplicated().sum()

    duplicate_times = (
        df["timestamp_utc"].dropna().duplicated().sum()
    )

    print("\nDuplicate rows:", duplicate_rows)
    print("Duplicate timestamps:", duplicate_times)

    # Statistical summary
    print("\nStatistical Summary:")
    print(df.describe().round(2).T)

    # Basic error detection
    errors = {
        "invalid_timestamp":
            df["timestamp_utc"].isna().sum(),

        "humidity_above_100":
            (df["rh_pct"] > 100).sum(),

        "negative_humidity":
            (df["rh_pct"] < 0).sum(),

        "negative_wind_speed":
            (df["wind_kmh"] < 0).sum(),

        "invalid_wind_direction":
            ((df["wind_dir_deg"] < 0) |
             (df["wind_dir_deg"] > 360)).sum(),

        "negative_rainfall":
            (df["rain_mm"] < 0).sum(),

        "negative_sunlight":
            (df["ghi_wm2"] < 0).sum(),

        "invalid_pressure":
            (df["pressure_hpa"] <= 0).sum()
    }

    print("\nPotential Errors:")

    for error, count in errors.items():
        print(error, ":", count)

    # Check missing timestamps
    timestamps = (
        df["timestamp_utc"]
        .dropna()
        .drop_duplicates()
        .sort_values()
    )

    if not timestamps.empty:

        expected = pd.date_range(
            start=timestamps.min(),
            end=timestamps.max(),
            freq="10min"
        )

        missing_timestamps = len(
            expected.difference(timestamps)
        )

    else:
        missing_timestamps = None

    print("Missing timestamps:", missing_timestamps)

    # Store station summary
    summary.append({
        "station_id": station,
        "total_rows": len(df),
        "missing_values": df.isnull().sum().sum(),
        "duplicate_rows": duplicate_rows,
        "duplicate_timestamps": duplicate_times,
        "missing_timestamps": missing_timestamps,
        "min_temperature": df["temp_c"].min(),
        "max_temperature": df["temp_c"].max(),
        **errors
    })

    # Generate graphs
    plot_df = (
        df.dropna(subset=["timestamp_utc"])
        .sort_values("timestamp_utc")
        .set_index("timestamp_utc")
    )

    if not plot_df.empty:

        plot_df.plot(
            subplots=True,
            figsize=(15, 16),
            title=f"{station} Weather Analysis",
            grid=True
        )

        plt.tight_layout()

        plt.savefig(
            output_folder / f"{station}_analysis.png",
            dpi=120
        )

        plt.close("all")

    print("\nAnalysis completed for", station)


# Create combined summary CSV
summary_df = pd.DataFrame(summary)

summary_df.to_csv(
    output_folder / "eda_summary.csv",
    index=False
)

# Display combined summary
print("\n" + "=" * 60)
print("ALL STATIONS SUMMARY")
print("=" * 60)

print(summary_df.to_string(index=False))


# Read station metadata
stations = pd.read_csv("data/stations.csv")

print("\nSTATION METADATA:")
print(stations.to_string(index=False))


# Read maintenance log
with open(
    "data/maintenance_log.md",
    "r",
    encoding="utf-8"
) as file:

    maintenance = file.read()

print("\nMAINTENANCE LOG:")
print(maintenance)


print("\n" + "=" * 60)
print("EDA COMPLETED SUCCESSFULLY")
print("Stations analysed:", len(files))
print("Results saved in data/analysis/")
print("=" * 60)
