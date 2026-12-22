# EthioMove
**Smart Public Transportation Tracking and Scheduling System — Python desktop prototype**

EthioMove is a school-project demonstration built with Python and Tkinter.

## Current features
- Modern desktop dashboard with a left navigation sidebar.
- Transport map with a schematic route and animated demo vehicles.
- Journey planner for the included sample stops.
- Route directory with illustrative journey and waiting times.
- Demo vehicle status page.
- Basic admin overview.
- Clearly labelled simulated transport data.

## Important limitations
This is a demonstration, not a live transport service. Vehicle positions are simulated. Stops, routes, waiting times, journey times and passenger levels are illustrative examples. The application does not connect to GPS devices, buses, transport operators, passenger-counting sensors, live traffic, or a real database.

## Run on Windows
1. Download the project files into the same folder.
2. Open Command Prompt in that folder.
3. Run:

```bash
py main.py
```

The application uses Python's standard library; no extra pip packages are needed.

## Project files
- `main.py` — Tkinter interface and application pages.
- `routes.py` — sample Addis Ababa stops and routes.
- `gps_simulator.py` — simulated vehicle movement.

## Possible future improvements
- Store editable routes and stops in SQLite.
- Add a permission-based admin editor.
- Add a map based on verified public geographic data.
- Connect to authorized real-time location feeds if a transport partner and hardware/data source become available.
- Add an AI journey assistant using an approved API.

Any real-world deployment would need validated transport data, operator permission, reliable communications, and privacy safeguards.
