# EthioMove
**Smart Public Transportation Tracking and Scheduling System — Python desktop school-project prototype**

EthioMove is a desktop demonstration built with Python, Tkinter and SQLite. It is inspired by public-transit journey-planning systems, but uses its own implementation and sample data.

## Features
- Redesigned desktop dashboard with a dark navigation rail, clean header, status indicators, and summary cards.
- Schematic transport map with animated simulated vehicle markers.
- Dedicated pages for journey planning, routes, fleet, fares, assistant, and data management.

- Journey planner that searches the included sample routes.
- Route directory.

- Fare information page with illustrative sample fares.
- Offline journey assistant for common questions about the sample data.
- Admin panel to add/edit/delete sample routes and add/delete stops.
- SQLite database that saves route and stop changes between launches.

## Run on Windows
1. Download or clone the repository.
2. Keep `main.py`, `database.py`, and `gps_simulator.py` in the same folder.
3. Open Command Prompt in that folder.
4. Run:

```bash
py main.py
```

No third-party pip packages are required. The app creates `ethiomove.db` automatically on first launch.

## Project files
- `main.py` — Tkinter interface, pages, journey planner, assistant and admin tools.
- `database.py` — SQLite database and data operations.
- `routes.py` — original sample route data (kept as a reference data file).
- `gps_simulator.py` — simulated vehicle movement.

## Important limitations
This is a school-project prototype, not a live transport service. Stops, routes, fares, journey times, waiting times, passenger levels and vehicle positions are sample/demo data. The schematic map is not a geographic map. The assistant works offline with simple built-in responses; it is not a connected generative-AI model. The app does not connect to real GPS devices, buses, transport operators, passenger-counting sensors, live traffic, or a real-time public transport feed.

A real deployment would require verified route and fare data, operator permission, authorized GPS/location feeds or hardware, reliable communications, privacy safeguards, and further testing.

## Suggested demonstration
1. Open Dashboard and show the overview.
2. Open Transport Map and observe the moving demo vehicle markers.
3. Use Journey Planner to search between Bole and Piassa.
4. Browse Routes and Fares.
5. Ask the Assistant about available routes.
6. Open Admin, add a sample stop, create a route using that stop, and restart the app to demonstrate SQLite persistence.
