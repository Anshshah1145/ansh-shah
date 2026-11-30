
from pathlib import Path
import pandas as pd
import numpy as np

root = Path("tests/sample_data")

(root / "weather").mkdir(parents=True, exist_ok=True)
(root / "gps").mkdir(parents=True, exist_ok=True)

rng = np.random.default_rng(42)

timestamps = pd.date_range(
    "2025-06-01",
    periods=1440,
    freq="10min"
)

# Create a new station not present in original data
df = pd.DataFrame({
    "timestamp_utc": timestamps,
    "temp_c": rng.uniform(15, 20, 1440).round(1),
    "rh_pct": rng.uniform(40, 80, 1440).round(1),
    "pressure_hpa": rng.uniform(900, 905, 1440).round(1),
    "wind_kmh": rng.uniform(5, 15, 1440).round(1),
    "wind_dir_deg": rng.uniform(0, 360, 1440).round(1),
    "rain_mm": np.zeros(1440),
    "ghi_wm2": np.zeros(1440)
})

# Error 1: Invalid humidity
df.loc[100:109, "rh_pct"] = 105

# Error 2: Temperature spike
df.loc[200, "temp_c"] = 18
df.loc[201, "temp_c"] = 85
df.loc[202, "temp_c"] = 18

# Error 3: Stuck temperature sensor
df.loc[300:399, "temp_c"] = 6.5

# Error 4: Missing measurement
df.loc[500, "pressure_hpa"] = np.nan

# Error 5: Missing records
df = df.drop(index=range(600, 610))

# Error 6: Negative wind speed
df.loc[700, "wind_kmh"] = -5

# Error 7: Duplicate records
df = pd.concat(
    [df, df.loc[800:809]],
    ignore_index=True
)

df.to_csv(
    root / "weather/S99.csv",
    index=False
)

# Station metadata
metadata = pd.DataFrame([{
    "station_id": "S99",
    "name": "Synthetic Test Station",
    "lat": 39.75,
    "lon": -105.00,
    "elevation_m": 1600,
    "installed": "2025-01-01",
    "logger_interval_min": 10
}])

metadata.to_csv(
    root / "stations.csv",
    index=False
)

# Empty GPS file for basic weather testing
(root / "gps/S99.nmea").write_text("")

# Maintenance log
(root / "maintenance_log.md").write_text(
    "# Synthetic maintenance log\n"
)

print("Synthetic test dataset created.")
print("Station: S99")
print("Seven intentional problems added.")
print("Location:", root)
