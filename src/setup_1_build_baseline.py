import geopandas as gpd
import duckdb
from shapely.geometry import LineString

con = duckdb.connect("data/analysis.duckdb", read_only=True)

baseline = con.sql("""
    SELECT
        c.corridor_id,  
        c.from_stop_id, 
        c.to_stop_id, 
        c.lon1,
        c.lat1,
        c.lon2,
        c.lat2,
        s.am_secs,
        s.pm_secs,
        s.am_n,
        s.pm_n 
    FROM corridor_segments c
    JOIN seg_stats s ON c.from_stop_id = s.from_stop_id AND c.to_stop_id = s.to_stop_id
    WHERE c.corridor_id in (
            SELECT 
                corridor_id
            FROM corridors
            ORDER BY rider_minutes_lost DESC
            LIMIT 20
                )
""").df()

lines = []
for row in baseline.itertuples():
    start = (row.lon1, row.lat1)
    end = (row.lon2, row.lat2)
    lines.append(LineString([start,end]))

gdf = gpd.GeoDataFrame(baseline, geometry=lines, crs="EPSG:4326")
gdf.to_file("data/baseline_segments.geojson", driver="GeoJSON")
print(len(gdf))


