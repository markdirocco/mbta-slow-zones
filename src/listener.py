from mbta_logger import fetch_feed, feed_to_rows
import time

import pandas as pd
import duckdb

from datetime import datetime
from zoneinfo import ZoneInfo

from arc_login import get_login

LAYER_ID = "d7edd580bc2a4e22ad1400509f0fc4b5"
NUM_POLLS = 20
POLL_SECONDS = 15
FORCE_PERIOD = None
COLUMNS = [
    "vehicle_id", "vehicle_label", "route_id", "trip_id", "direction_id",
    "lat", "lon", "bearing", "speed_mps", "current_status",
    "stop_id", "stop_sequence", "occupancy", "vehicle_ts", "fetched_ts",
]  

def pick_period():
    now = datetime.now(ZoneInfo("America/New_York"))
    hour = now.hour
    weekday = now.weekday()

    if weekday >= 5:
        return None
    if 7 <= hour <= 9:
        return "am"
    if 16 <= hour <= 18:
        return "pm"
    if 20 <= hour <= 22:
        return "night"
    return None

def load_baseline(layer):
    result = layer.query(return_geometry=False)
    rows = []
    for feature in result.features:
        rows.append(feature.attributes)
    baseline = pd.DataFrame(rows)
    return baseline


def collect_rows():
    all_rows = []
    for poll in range(NUM_POLLS):
        fetched_ts = int(time.time())
        feed = fetch_feed()
        rows = feed_to_rows(feed, fetched_ts)
        all_rows.extend(rows) 
        print(f"Poll {poll + 1}: {len(rows)} vehicles")
        time.sleep(POLL_SECONDS)
    return all_rows


def find_segments(all_rows):
    df = pd.DataFrame(all_rows, columns=COLUMNS)

    stop_events = duckdb.sql("""
        SELECT
            trip_id,
            route_id,
            stop_sequence,
            ANY_VALUE(stop_id) AS stop_id,
            MIN(vehicle_ts) FILTER (WHERE current_status = 2) AS first_transit,
            MIN(vehicle_ts) FILTER (WHERE current_status = 1) AS first_stopped
        FROM df
        WHERE vehicle_id LIKE 'y%'
          AND trip_id IS NOT NULL
          AND stop_sequence IS NOT NULL
        GROUP BY trip_id, route_id, stop_sequence
    """).df()

    segments = duckdb.sql("""
        WITH e AS (
            SELECT *,
                LAG(stop_id)        OVER w AS from_stop_id,
                LAG(stop_sequence)  OVER w AS prev_seq,
                LEAD(first_transit) OVER w AS next_transit
            FROM stop_events
            WINDOW w AS (PARTITION BY trip_id ORDER BY stop_sequence)
        )
        SELECT
            route_id,
            from_stop_id,
            stop_id AS to_stop_id,
            LEAST(COALESCE(first_stopped, next_transit),
                  COALESCE(next_transit, first_stopped)) - first_transit AS live_secs
        FROM e
        WHERE prev_seq = stop_sequence - 1
          AND first_transit IS NOT NULL
    """).df()

    return segments


def compare(segments, baseline, period):
    typical_col = f"{period}_secs"

    matched = duckdb.sql("""
        SELECT
            b.ObjectId,
            s.route_id,
            s.from_stop_id,
            s.to_stop_id,
            s.live_secs,
            b.am_secs,
            b.pm_secs,
            b.night_secs
        FROM segments s
        JOIN baseline b
            ON s.from_stop_id = b.from_stop_id
            AND s.to_stop_id = b.to_stop_id
        WHERE s.live_secs BETWEEN 1 AND 900
    """).df()

    results = duckdb.sql(f"""
        SELECT
            ObjectId,
            AVG(live_secs) AS live_secs,
            COUNT(*) AS n_buses,
            ANY_VALUE({typical_col}) AS typical_secs,
            (AVG(live_secs) - ANY_VALUE({typical_col})) / ANY_VALUE({typical_col}) * 100 AS pct_slower
        FROM matched
        GROUP BY ObjectId
        HAVING ANY_VALUE({typical_col}) IS NOT NULL
        ORDER BY pct_slower DESC
    """).df()

    return results

def write_results(layers, results):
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
    edit_result = layers.edit_features(updates=updates)
    ok = sum(1 for r in edit_result["updateResults"] if r["success"])
    print(f"Updated {ok} of {len(updates)} segments")

def main():
    period = FORCE_PERIOD or pick_period()
    if period is None:
        print("Outside rush hours or weekend. Skipping.")
        return
    gis = get_login()
    layer = gis.content.get(LAYER_ID).layers[0]
    baseline = load_baseline(layer)
    all_rows = collect_rows()
    segments = find_segments(all_rows)
    results = compare(segments, baseline, period)
    write_results(layer, results)

if __name__ == "__main__":
    main()








