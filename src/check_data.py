import duckdb
con = duckdb.connect("data/analysis.duckdb", read_only=True)
con.sql("SHOW TABLES").show()

con.sql("SELECT * FROM corridor_segments").show()
con.sql("SELECT * FROM seg_stats").show()

con.sql("""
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
""").show()

        