
import argparse
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd


# ==========================================
# CONFIGURATION
# ==========================================

STEP = pd.Timedelta(minutes=10)

CHANNELS = [
    "temp_c",
    "rh_pct",
    "pressure_hpa",
    "wind_kmh",
    "wind_dir_deg",
    "rain_mm",
    "ghi_wm2"
]

COLS = [
    "station_id",
    "channel",
    "start_utc",
    "end_utc",
    "issue",
    "action",
    "note"
]


# ==========================================
# 1. GROUP CONSECUTIVE TIMESTAMPS
# ==========================================

def intervals(times):

    t = sorted(set(pd.DatetimeIndex(times).dropna()))

    if not t:
        return

    a = b = t[0]

    for x in t[1:]:

        if x - b != STEP:
            yield a, b
            a = x

        b = x

    yield a, b


# ==========================================
# 2. CALCULATE DISTANCE BETWEEN LOCATIONS
# ==========================================

def distance(a, b, c, d):

    return 111195 * math.hypot(
        a - c,
        (b - d) * math.cos(
            math.radians((a + c) / 2)
        )
    )


# ==========================================
# 3. CONVERT GPS COORDINATES
# ==========================================

def coord(x, h):

    v = float(x)

    deg = int(v // 100)

    m = v - deg * 100

    if not 0 <= m < 60 or h not in "NSEW":
        raise ValueError("Invalid coordinate")

    return (deg + m / 60) * (
        -1 if h in "SW" else 1
    )


# ==========================================
# 4. READ AND VALIDATE GPS FILES
# ==========================================

def gps_read(path):

    fixes = []
    clocks = []
    bad = 0

    for line in path.read_text().splitlines():

        try:

            stamp, sentence = line.split(",", 1)

            logger = pd.Timestamp(stamp, tz="UTC")

            body, checksum = sentence[1:].rsplit("*", 1)

            xor = 0

            for c in body:
                xor ^= ord(c)

            # Reject corrupted GPS sentences
            if xor != int(checksum, 16):

                bad += 1
                continue

            f = body.split(",")

            kind = f[0][-3:]

            # RMC contains GPS date and time
            if kind == "RMC" and f[2] == "A":

                actual = pd.to_datetime(
                    f[9] + f[1][:6],
                    format="%d%m%y%H%M%S",
                    utc=True
                )

                clocks.append((
                    logger,
                    actual,
                    (actual - logger).total_seconds()
                ))

                lat = coord(f[3], f[4])
                lon = coord(f[5], f[6])

                alt = np.nan

            # GGA contains location and elevation
            elif kind == "GGA" and int(f[6]) > 0:

                lat = coord(f[2], f[3])
                lon = coord(f[4], f[5])

                alt = float(f[9])

            else:
                continue

            if abs(lat) <= 90 and abs(lon) <= 180:

                fixes.append((lat, lon, alt))

        except (ValueError, IndexError, TypeError):

            bad += 1

    fixes_df = pd.DataFrame(
        fixes,
        columns=["lat", "lon", "alt"]
    )

    clocks_df = pd.DataFrame(
        clocks,
        columns=["logger", "gps", "offset"]
    )

    return fixes_df, clocks_df, bad


# ==========================================
# 5. CALCULATE SOLAR ELEVATION
# ==========================================

def solar_elevation(t, lat, lon):

    # Approximate NOAA solar geometry

    hour = t.hour + t.minute / 60

    g = (
        2 * np.pi / 365 *
        (t.dayofyear - 1 + (hour - 12) / 24)
    )

    eq = 229.18 * (
        0.000075
        + 0.001868 * np.cos(g)
        - 0.032077 * np.sin(g)
        - 0.014615 * np.cos(2 * g)
        - 0.040849 * np.sin(2 * g)
    )

    dec = (
        0.006918
        - 0.399912 * np.cos(g)
        + 0.070257 * np.sin(g)
        - 0.006758 * np.cos(2 * g)
        + 0.000907 * np.sin(2 * g)
        - 0.002697 * np.cos(3 * g)
        + 0.00148 * np.sin(3 * g)
    )

    ha = np.radians(
        (hour * 60 + eq + 4 * lon) / 4 - 180
    )

    phi = np.radians(lat)

    return np.degrees(
        np.arcsin(
            np.clip(
                np.sin(phi) * np.sin(dec)
                + np.cos(phi) * np.cos(dec) * np.cos(ha),
                -1,
                1
            )
        )
    )


# ==========================================
# 6. MAIN PROGRAM
# ==========================================

def main():

    parser = argparse.ArgumentParser(
        description="Weather Station Data Quality Checker"
    )

    parser.add_argument(
        "data_folder",
        type=Path,
        help="Path to the data folder"
    )

    root = parser.parse_args().data_folder

    flags = []

    # Store a detected problem
    def add(s, c, a, b, i, action, n):

        flags.append([
            s,
            c,
            a.strftime("%Y-%m-%d %H:%M"),
            b.strftime("%Y-%m-%d %H:%M"),
            i,
            action,
            n
        ])

    # Group affected readings into intervals
    def mark(s, c, d, mask, i, action, n):

        for a, b in intervals(
            d.index[mask.fillna(False)]
        ):

            add(s, c, a, b, i, action, n)

    # Find a file inside the data folder
    def find(name):

        paths = list(root.rglob(name))

        if len(paths) != 1:

            raise SystemExit(
                f"Expected one {name}, found {len(paths)}"
            )

        return paths[0]

    print("=" * 60)
    print("WEATHER STATION DATA QUALITY CHECKER")
    print("=" * 60)


    # ======================================
    # 7. LOAD STATION METADATA
    # ======================================

    meta = pd.read_csv(
        find("stations.csv")
    ).set_index("station_id")


    # ======================================
    # 8. READ MAINTENANCE LOG
    # ======================================

    notes = []

    for line in find(
        "maintenance_log.md"
    ).read_text().splitlines():

        m = re.match(
            r"(\d{4}-\d\d-\d\d)\s+(\S+)\s+(.*)",
            line
        )

        if m:

            notes.append((
                pd.Timestamp(m[1], tz="UTC"),
                m[2],
                m[3]
            ))

    data = {}
    locations = {}


    # ======================================
    # 9. LOAD WEATHER AND GPS DATA
    # ======================================

    for s, m in meta.iterrows():

        print(f"\nLoading station {s}")

        d = pd.read_csv(find(f"{s}.csv"))

        d["timestamp_utc"] = pd.to_datetime(
            d.timestamp_utc,
            utc=True,
            errors="coerce"
        )

        print(
            s,
            "Invalid timestamps:",
            d.timestamp_utc.isna().sum()
        )

        d = d.dropna(
            subset=["timestamp_utc"]
        ).copy()

        for c in CHANNELS:

            d[c] = pd.to_numeric(
                d[c],
                errors="coerce"
            ).replace(
                [np.inf, -np.inf],
                np.nan
            )

        if d.empty:
            continue

        start = d.timestamp_utc.min()
        end = d.timestamp_utc.max()

        fixes, clock, bad = gps_read(
            find(f"{s}.nmea")
        )

        print(s, "Bad GPS sentences:", bad)

        lat = float(m.lat)
        lon = float(m.lon)


        # ==================================
        # 10. CHECK GPS LOCATION
        # ==================================

        if len(fixes) >= 10:

            x, y = fixes[["lat", "lon"]].median()

            dist = distance(lat, lon, x, y)

            stable = np.mean([
                distance(x, y, a, b) < 100
                for a, b in zip(
                    fixes.lat,
                    fixes.lon
                )
            ])

            if stable >= 0.9 and dist > 500:

                add(
                    s,
                    "metadata",
                    start,
                    end,
                    "Wrong station coordinates",
                    "correct",
                    f"GPS consistently places the station "
                    f"{dist / 1000:.2f} km from its listed "
                    f"location; use latitude {x:.6f} "
                    f"and longitude {y:.6f}."
                )

                lat, lon = x, y


            # ==============================
            # 11. CHECK STATION ELEVATION
            # ==============================

            alt = fixes.alt.dropna()

            if (
                len(alt) >= 10
                and abs(
                    alt.median() - m.elevation_m
                ) > 100
                and alt.quantile(0.9)
                - alt.quantile(0.1) < 50
            ):

                add(
                    s,
                    "metadata",
                    start,
                    end,
                    "Wrong station elevation",
                    "correct",
                    f"GPS elevation differs from the listed "
                    f"value by "
                    f"{alt.median() - m.elevation_m:.0f} m; "
                    f"use {alt.median():.0f} m until confirmed."
                )

        locations[s] = (lat, lon)


        # ==================================
        # 12. DETECT AND CORRECT CLOCK ERRORS
        # ==================================

        if len(clock) >= 5:

            clock = clock.sort_values("gps")

            clock["rounded"] = (
                clock.offset / 60
            ).round() * 60

            clock["group"] = (
                clock.rounded.ne(
                    clock.rounded.shift()
                )
            ).cumsum()

            for _, g in clock.groupby("group"):

                off = g.rounded.iloc[0]

                if len(g) < 5 or abs(off) < 120:
                    continue

                jumps = d.timestamp_utc.diff()

                candidates = np.flatnonzero(
                    (
                        jumps - (
                            STEP - pd.Timedelta(seconds=off)
                        )
                    ).abs()
                    <= pd.Timedelta(seconds=60)
                )

                candidates = [
                    j for j in candidates
                    if abs(
                        d.timestamp_utc.iloc[j]
                        - g.logger.iloc[0]
                    ) <= pd.Timedelta(hours=3)
                ]

                if (
                    len(candidates) == 1
                    and g.gps.max() >= clock.gps.max()
                    - pd.Timedelta(hours=3)
                ):

                    j = candidates[0]

                    old = d.timestamp_utc.iloc[j:].copy()

                    corrected = old + pd.Timedelta(
                        seconds=off
                    )

                    if (
                        corrected.is_monotonic_increasing
                        and corrected.iloc[0]
                        - d.timestamp_utc.iloc[j - 1]
                        == STEP
                    ):

                        add(
                            s,
                            "all",
                            old.min(),
                            old.max(),
                            "Wrong recording time",
                            "correct",
                            f"{len(g)} GPS readings confirm "
                            f"a clock offset; shift timestamps "
                            f"by {off / 3600:+g} hours on CSV "
                            f"lines {j + 2} to {len(d) + 1}, "
                            f"counting the header as line 1."
                        )

                        d.loc[
                            d.index[j:],
                            "timestamp_utc"
                        ] = corrected

                        continue

                add(
                    s,
                    "all",
                    g.logger.min(),
                    g.logger.max(),
                    "Unresolved clock offset",
                    "exclude",
                    f"{len(g)} GPS fixes indicate "
                    f"{off / 3600:+g} hours but the "
                    f"affected row boundary is uncertain."
                )


        # ==================================
        # 13. DETECT EXACT DUPLICATES
        # ==================================

        d = d.set_index("timestamp_utc")

        dup = (
            d.reset_index()
            .duplicated()
            .to_numpy()
        )

        mark(
            s,
            "all",
            d,
            pd.Series(dup, index=d.index),
            "Repeated records",
            "correct",
            "The same readings appear more than once; "
            "keep one copy of each row."
        )

        d = (
            d.reset_index()
            .drop_duplicates()
            .set_index("timestamp_utc")
        )


        # ==================================
        # 14. DETECT CONFLICTING TIMESTAMPS
        # ==================================

        conflict = d.index.duplicated(False)

        mark(
            s,
            "all",
            d,
            pd.Series(conflict, index=d.index),
            "Conflicting timestamps",
            "exclude",
            "Different measurements share a timestamp "
            "and cannot be uniquely assigned."
        )

        d = d.loc[~conflict].sort_index()

        data[s] = d

    if not data:

        raise SystemExit("No valid weather data")


    # ======================================
    # 15. CREATE EXPECTED TIMELINE
    # ======================================

    expected = pd.date_range(
        min(d.index.min() for d in data.values()),
        max(d.index.max() for d in data.values()),
        freq=STEP
    )


    # ======================================
    # 16. WEATHER DATA VALIDATION
    # ======================================

    for s, d in data.items():

        print(f"Checking weather data: {s}")


        # ==================================
        # 17. DETECT MISSING RECORDS
        # ==================================

        for a, b in intervals(
            expected.difference(d.index)
        ):

            count = int((b - a) / STEP) + 1

            add(
                s,
                "all",
                a,
                b,
                "Missing records",
                "exclude",
                f"{count} expected ten-minute readings "
                f"are missing; do not fill them with "
                f"guessed values."
            )


        # ==================================
        # 18. PHYSICAL RANGE VALIDATION
        # ==================================

        rules = {

            "rh_pct": (
                (d.rh_pct < 0)
                | (d.rh_pct > 100)
            ),

            "wind_kmh": d.wind_kmh < 0,

            "wind_dir_deg": (
                (d.wind_dir_deg < 0)
                | (d.wind_dir_deg > 360)
            ),

            "rain_mm": d.rain_mm < 0,

            "pressure_hpa": d.pressure_hpa <= 0,

            "ghi_wm2": d.ghi_wm2 < -10
        }

        names = {

            "rh_pct":
                "Invalid humidity",

            "wind_kmh":
                "Invalid wind speed",

            "wind_dir_deg":
                "Invalid wind direction",

            "rain_mm":
                "Invalid rainfall",

            "pressure_hpa":
                "Invalid air pressure",

            "ghi_wm2":
                "Invalid sunlight reading"
        }

        limits = {

            "rh_pct":
                "Humidity is outside the 0 to 100% range.",

            "wind_kmh":
                "Wind speed is negative.",

            "wind_dir_deg":
                "Wind direction is outside 0 to 360 degrees.",

            "rain_mm":
                "Rainfall is negative.",

            "pressure_hpa":
                "Air pressure is zero or negative.",

            "ghi_wm2":
                "Sunlight reading is below -10 W/m2."
        }


        # ==================================
        # 19. DETECT MISSING MEASUREMENTS
        # ==================================

        for c in CHANNELS:

            mark(
                s,
                c,
                d,
                d[c].isna(),
                "Missing measurement",
                "exclude",
                "The reading is empty or is not a number."
            )

            if c in rules:

                mark(
                    s,
                    c,
                    d,
                    rules[c],
                    names[c],
                    "exclude",
                    limits[c]
                )


        # ==================================
        # 20. DETECT STUCK SENSORS
        # ==================================

        for c in [
            "temp_c",
            "pressure_hpa",
            "rh_pct"
        ]:

            v = d[c]

            groups = (
                v.ne(v.shift())
                |
                d.index.to_series().diff().ne(STEP)
            ).cumsum()

            for _, g in v.groupby(groups):

                if (
                    len(g) >= 72
                    and pd.notna(g.iloc[0])
                    and (
                        c != "rh_pct"
                        or 0 <= g.iloc[0] < 100
                    )
                ):

                    add(
                        s,
                        c,
                        g.index[0],
                        g.index[-1],
                        "Sensor stuck at one value",
                        "exclude",
                        f"The sensor reports the same "
                        f"value ({g.iloc[0]:g}) for "
                        f"{len(g)} readings in a row."
                    )


        # ==================================
        # 21. DETECT TEMPERATURE SPIKES
        # ==================================

        v = d.temp_c

        p = v.shift()

        n = v.shift(-1)

        t = d.index.to_series()

        spike_mask = (
            ((v - p).abs() > 15)
            &
            ((v - n).abs() > 15)
            &
            ((p - n).abs() < 5)
            &
            t.diff().eq(STEP)
            &
            (t.shift(-1) - t).eq(STEP)
        )

        mark(
            s,
            "temp_c",
            d,
            spike_mask,
            "Sudden temperature error",
            "exclude",
            "The temperature differs by more than "
            "15 C from both nearby readings, which "
            "agree within 5 C."
        )


        # ==================================
        # 22. DETECT SUNLIGHT AT NIGHT
        # ==================================

        lat, lon = locations[s]

        elev = solar_elevation(
            d.index,
            lat,
            lon
        )

        night = (
            pd.Series(
                elev < -8,
                index=d.index
            )
            &
            (d.ghi_wm2 > 50)
        )

        for a, b in intervals(d.index[night]):

            if b - a >= STEP * 2:

                add(
                    s,
                    "ghi_wm2",
                    a,
                    b,
                    "Nighttime irradiance",
                    "exclude",
                    "Irradiance exceeds 50 W/m2 for at "
                    "least three readings with the sun "
                    "below -8 degrees."
                )


    # ======================================
    # 23. CROSS-STATION COMPARISON
    # ======================================

    for s, d in data.items():

        peers = [
            v for k, v in data.items()
            if k != s
        ]

        if not peers:
            continue

        for date, station, note in notes:

            if station != s:
                continue

            text = note.lower()


            # ==============================
            # 24. CHECK SENSOR CHANGES
            #     AFTER MAINTENANCE
            # ==============================

            sensor_checks = [

                (
                    "pressure_hpa",
                    ("pressure", "board")
                ),

                (
                    "wind_kmh",
                    ("anemometer",)
                ),

                (
                    "temp_c",
                    ("repaint", "paint")
                )
            ]

            for c, keywords in sensor_checks:

                if not any(
                    k in text for k in keywords
                ):
                    continue

                peer = pd.concat(
                    [p[c] for p in peers],
                    axis=1
                ).median(axis=1).reindex(d.index)

                if c != "wind_kmh":

                    v = d[c] - peer

                else:

                    v = d[c] / peer.where(peer > 3)

                daily = v.resample("D").median()

                before = daily.loc[
                    (
                        daily.index >= date
                        - pd.Timedelta(days=7)
                    )
                    &
                    (daily.index < date)
                ]

                after = daily.loc[
                    (daily.index > date)
                    &
                    (
                        daily.index <= date
                        + pd.Timedelta(days=7)
                    )
                ]

                if (
                    len(before.dropna()) < 4
                    or len(after.dropna()) < 4
                ):
                    continue

                a = before.median()

                b = after.median()

                threshold = (
                    3 if c == "pressure_hpa" else 2
                )


                # ==========================
                # 25. WIND SPEED SCALING
                # ==========================

                if c == "wind_kmh":

                    if not (
                        a > 0
                        and b > 0
                        and (
                            b / a < 0.55
                            or b / a > 1.8
                        )
                    ):
                        continue

                    factor = a / b

                    evidence = (
                        f"Wind speed relative to other "
                        f"stations fell or rose from "
                        f"{a:.2f} to {b:.2f} after "
                        f"maintenance; verify the possible "
                        f"correction factor of {factor:.2f} "
                        f"before using it."
                    )


                # ==========================
                # 26. PRESSURE AND
                #     TEMPERATURE SHIFTS
                # ==========================

                else:

                    if abs(b - a) < threshold:
                        continue

                    unit = (
                        "hPa"
                        if c == "pressure_hpa"
                        else "C"
                    )

                    evidence = (
                        f"Readings shifted by "
                        f"{b - a:+.1f} {unit} compared "
                        f"with other stations after "
                        f"maintenance; check the sensor "
                        f"before using these readings."
                    )


                # Check whether the change continues

                tail = daily.loc[
                    daily.index > date
                ].dropna()

                persistent = (
                    abs(tail - b) < abs(tail - a)
                ).mean()

                if persistent >= 0.75:

                    affected = d.index[
                        d.index >= date
                        + pd.Timedelta(days=1)
                    ]

                    if len(affected):

                        issue_names = {

                            "pressure_hpa":
                                "Pressure changed after repair",

                            "wind_kmh":
                                "Wind speed changed after repair",

                            "temp_c":
                                "Temperature changed after maintenance"
                        }

                        add(
                            s,
                            c,
                            affected.min(),
                            affected.max(),
                            issue_names[c],
                            "exclude",
                            evidence
                        )


            # ==============================
            # 27. RAIN GAUGE BLOCKAGE
            # ==============================

            if (
                "rain" in text
                and any(
                    k in text
                    for k in [
                        "leaves",
                        "block",
                        "clean",
                        "funnel"
                    ]
                )
            ):

                peer = pd.concat(
                    [p.rain_mm for p in peers],
                    axis=1
                ).max(axis=1).reindex(d.index)

                mask = (
                    (d.index >= date)
                    &
                    (
                        d.index < date
                        + pd.Timedelta(days=1)
                    )
                    &
                    (d.rain_mm > 5)
                    &
                    (
                        d.rain_mm
                        > peer.fillna(np.inf) * 5
                    )
                )

                mark(
                    s,
                    "rain_mm",
                    d,
                    pd.Series(mask, index=d.index),
                    "Possible rain gauge blockage",
                    "exclude",
                    "Heavy rain readings appeared on "
                    "the day the gauge was cleaned, "
                    "unlike nearby stations; trapped "
                    "water may have been released."
                )


    # ======================================
    # 28. GENERATE FINAL FLAGS.CSV
    # ======================================

    result = pd.DataFrame(
        flags,
        columns=COLS
    )

    result = result.drop_duplicates()

    result = result.sort_values([
        "station_id",
        "start_utc",
        "channel"
    ])

    result.to_csv(
        "flags.csv",
        index=False
    )


    # ======================================
    # 29. DISPLAY FINAL RESULTS
    # ======================================

    print("\n" + "=" * 60)
    print("CHECKING COMPLETED")
    print("=" * 60)

    print("\nStations checked:", len(data))

    print("\nProblems detected:")

    print(
        result.groupby([
            "station_id",
            "issue"
        ]).size().to_string()
    )

    print("\nTotal flags:", len(result))

    print("\nOutput saved to flags.csv")


# ==========================================
# START PROGRAM
# ==========================================

if __name__ == "__main__":

    main()
