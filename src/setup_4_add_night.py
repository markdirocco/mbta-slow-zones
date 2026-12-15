# RUN ONCE: adds night_secs and night_n fields to the layer and fills them from seg_stats.
# Running again will fail because the fields already exist.

import duckdb
from arc_login import get_login
from listener import load_baseline, LAYER_ID


gis = get_login()
layer = gis.content.get(LAYER_ID).layers[0]
print([f["name"] for f in layer.properties.fields])

new_fields = [
    {"name": "night_secs",    "type": "esriFieldTypeDouble",  "alias": "Night secs",   "nullable": True},
    {"name": "night_n",   "type": "esriFieldTypeInteger",  "alias": "Night trips", "nullable": True}
]

# layer.manager.add_to_definition({"fields": new_fields})

baseline = load_baseline(layer)

con = duckdb.connect("data/analysis.duckdb")

con.sql("SELECT * FROM baseline LIMIT 5").show()
con.sql("SELECT * FROM seg_stats LIMIT 5").show()

night = con.sql("""
    SELECT b.ObjectId, s.night_secs, s.night_n
    FROM baseline b
    JOIN seg_stats s
      ON b.from_stop_id = s.from_stop_id
     AND b.to_stop_id = s.to_stop_id
    WHERE s.night_secs IS NOT NULL
""").df()

updates = []
for row in night.itertuples():
    updates.append({"attributes": {
        "ObjectId": int(row.ObjectId),
        "night_secs": float(row.night_secs),
        "night_n": int(row.night_n)
    }})

result = layer.edit_features(updates=updates)

successes = sum(1 for r in result["updateResults"] if r["success"])
print(f"Updated {successes} of {len(updates)} segments")