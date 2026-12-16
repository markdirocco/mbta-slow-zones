import duckdb
from arc_login import get_login
from listener import load_baseline, LAYER_ID

gis = get_login()
layer = gis.content.get(LAYER_ID).layers[0]
df = load_baseline(layer)

duckdb.sql("""
    SELECT ObjectId, corridor_id, night_secs, live_secs, pct_slower, n_buses,
           to_timestamp(last_updated / 1000) AS updated
    FROM df
    WHERE live_secs IS NOT NULL
    ORDER BY last_updated DESC
""").show(max_rows=60)