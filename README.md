# mbta-slow-zones

Live map of where MBTA buses are running slower than normal, updated every 10 minutes.

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        A["MBTA GTFS-Realtime<br/>live bus positions"]
        B["Logged week<br/>13.8M positions, Nov 15-22<br/>(from bus-lane-timelapse)"]
    end

    subgraph Pipeline["Python pipeline (GitHub Actions, every 10 min, weekday rush hours + evenings)"]
        C["Poll every 15 s<br/>for ~5 min"]
        D["Time stop-to-stop<br/>trips"]
        E["Compare to typical<br/>travel time for the period<br/>(AM, PM, night)"]
        C --> D --> E
    end

    subgraph ArcGIS["ArcGIS Location Platform"]
        F[("Hosted feature layer<br/>296 segments<br/>typical + live times")]
        G["Read-only view"]
        F --> G
    end

    subgraph Pages["GitHub Pages"]
        H["Web map<br/>Maps SDK for JavaScript<br/>colored by % slower"]
    end

    A --> C
    E -- "edit_features" --> F
    B -. "baseline, built once" .-> F
    G -- "read-only API key" --> H
```
