from mbta_logger import fetch_feed, feed_to_rows
import time

from mbta_logger import fetch_feed, feed_to_rows
import time

import pandas as pd
import duckdb

from arc_login import get_login

LAYER_ID = "d7edd580bc2a4e22ad1400509f0fc4b5"

COLUMNS = [
    "vehicle_id", "vehicle_label", "route_id", "trip_id", "direction_id",
    "lat", "lon", "bearing", "speed_mps", "current_status",
    "stop_id", "stop_sequence", "occupancy", "vehicle_ts", "fetched_ts",
]

fetched_ts = int(time.time())

all_rows = []

for i in range(8):           # how many polls?
    fetched_ts = int(time.time())
    feed = fetch_feed()
    rows = feed_to_rows(feed, fetched_ts)
    all_rows.extend(rows)       
    print(f"Poll {i + 1}: {len(rows)} vehicles")
    time.sleep(15)            # wait between polls

print(f"Total rows: {len(all_rows)}")

df = pd.DataFrame(all_rows, columns=COLUMNS)
print(df.shape)
print(df.head())

buses = duckdb.sql("""
    SELECT DISTINCT
        vehicle_id,
        route_id,
        trip_id,
        stop_id,
        stop_sequence,
        vehicle_ts
    FROM df
    WHERE vehicle_id LIKE 'y%' AND stop_sequence IS NOT NULL
""").df()

events = duckdb.sql("""
    WITH ordered AS (
        SELECT
            trip_id,
            route_id,
            stop_id,
            stop_sequence,
            vehicle_ts,
            LAG(stop_id) OVER (PARTITION BY trip_id ORDER BY vehicle_ts) AS prev_stop_id,
            LAG(stop_sequence) OVER (PARTITION BY trip_id ORDER BY vehicle_ts) AS prev_seq
        FROM buses
    )
    SELECT
        trip_id,
        route_id,
        prev_stop_id AS passed_stop_id,
        prev_seq AS passed_seq,
        vehicle_ts AS event_ts
    FROM ordered
    WHERE stop_sequence > prev_seq
""").df()

segments = duckdb.sql("""
    WITH paired AS (
        SELECT
            trip_id,
            route_id,
            passed_stop_id,
            passed_seq,
            event_ts,
            LEAD(passed_stop_id) OVER (PARTITION BY trip_id ORDER BY passed_seq) AS next_stop_id,
            LEAD(passed_seq)     OVER (PARTITION BY trip_id ORDER BY passed_seq) AS next_seq,
            LEAD(event_ts)       OVER (PARTITION BY trip_id ORDER BY passed_seq) AS next_ts
        FROM events
    )
    SELECT
        route_id,
        passed_stop_id AS from_stop_id,
        next_stop_id   AS to_stop_id,
        next_ts - event_ts AS live_secs
    FROM paired
    WHERE next_seq = passed_seq + 1
""").df()


gis = get_login()
layer = gis.content.get(LAYER_ID).layers[0]

result = layer.query(return_geometry=False)

rows = []
for feature in result.features:
    rows.append(feature.attributes)

baseline = pd.DataFrame(rows)

print(baseline.columns)
print(len(baseline))


matched = duckdb.sql("""
    SELECT
        b.ObjectId,
        s.route_id,
        s.from_stop_id,
        s.to_stop_id,
        s.live_secs,
        b.am_secs,
        b.pm_secs
    FROM segments s
    JOIN baseline b
        ON s.from_stop_id = b.from_stop_id
        AND s.to_stop_id = b.to_stop_id
""").df()


results = duckdb.sql("""
    SELECT
        ObjectId,
        AVG(live_secs) AS live_secs,
        COUNT(*) AS n_buses,
        ANY_VALUE(pm_secs) AS typical_secs,
        (AVG(live_secs) - ANY_VALUE(pm_secs)) / ANY_VALUE(pm_secs) * 100 AS pct_slower
    FROM matched
    GROUP BY ObjectId
    ORDER BY pct_slower DESC
""").df()

now_ms = int(time.time() * 1000)

updates = []
for row in results.itertuples():
    updates.append({
        "attributes": {
            "ObjectId": int(row.ObjectId),
            "live_secs": float(row.live_secs),
            "pct_slower": round(float(row.pct_slower), 1),
            "n_buses": int(row.n_buses),
            "last_updated": now_ms,
        }
    })

edit_result = layer.edit_features(updates=updates)

ok = sum(1 for r in edit_result["updateResults"] if r["success"])
print(f"Updated {ok} of {len(updates)} segments")