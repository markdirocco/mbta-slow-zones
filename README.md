# mbta-slow-zones

Live map of where MBTA buses are running slower than normal, updated every 10 minutes.

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        RT["MBTA GTFS-Realtime<br/>live bus positions"]
        WK["Logged week<br/>13.8M positions, Nov 15-22<br/>(from bus-lane-timelapse)"]
    end

    subgraph Pipeline["Python pipeline (GitHub Actions, ~every 10 min)"]
        L["Listen ~5 min<br/>poll every 15 s"]
        T["Time stop-to-stop trips"]
        C["Compare to typical speed<br/>for segment + hour"]
        L --> T --> C
    end

    subgraph ArcGIS["ArcGIS Location Platform"]
        FL[("Hosted feature layer<br/>segments + typical speed by hour")]
    end

    subgraph Web["GitHub Pages"]
        M["Web map<br/>Maps SDK for JavaScript<br/>Arcade popups + legend"]
    end

    RT --> L
    WK -. "baseline, built once" .-> FL
    C -- "edit_features<br/>(app client ID + secret)" --> FL
    FL -- "read-only API key" --> M
```
