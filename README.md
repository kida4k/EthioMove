# EthioMove
**Smart Public Transportation Tracking and Scheduling System — Python desktop school-project prototype**

EthioMove is a desktop demonstration built with Python, Tkinter and SQLite. It is inspired by public-transit journey-planning systems, but uses its own implementation and sample data.

## Features
- Redesigned desktop dashboard with a dark navigation rail, clean header, status indicators, and summary cards.
- Addis Ababa geographic street map using OpenStreetMap tiles, with illustrative stop markers, a sample route line and simulated vehicle markers. (The Overview still includes a compact schematic preview.)
- Dedicated pages for journey planning, routes, fleet, fares, assistant, and data management.

- Journey planner that searches the included sample routes.
- Route directory.

- Fare information page with illustrative sample fares.
- Offline journey assistant for common questions about the sample data.
- Admin panel to add/edit/delete sample routes and add/delete stops.
- SQLite database that saves route and stop changes between launches.

## Run on Windows
1. Download or clone the repository.
2. Keep all project files in the same folder, including `map_view.py` and `requirements.txt`.
3. Open Command Prompt in that folder.
4. Install the map widget dependency:

```bash
py -m pip install -r requirements.txt
```

5. Start the desktop app:

```bash
py main.py
```

The app creates `ethiomove.db` automatically on first launch. The Addis Ababa street map needs an internet connection to load OpenStreetMap tiles.

## Project files
- `main.py` — Tkinter interface, pages, journey planner, assistant and admin tools.
- `database.py` — SQLite database and data operations.
- `routes.py` — original sample route data (kept as a reference data file).
- `gps_simulator.py` — simulated vehicle movement.
- `map_view.py` — Tkinter OpenStreetMap view centred on Addis Ababa.
- `requirements.txt` — third-party map widget dependency.

## Important limitations
This is a school-project prototype, not a live transport service. Stops, routes, fares, journey times, waiting times, passenger levels and vehicle positions are sample/demo data. The Overview map remains schematic; the Live Map page displays OpenStreetMap street tiles when internet access is available. Stop coordinates and vehicle paths on the map are approximate demo data, not verified public-transport stop locations or live vehicle positions. The assistant works offline with built-in responses. Optional Gemini AI mode can be enabled by setting `GEMINI_API_KEY` before starting the app. `ETHIOMOVE_GEMINI_MODEL` can optionally select another Gemini model. Keep the key private and never commit it to GitHub. The AI assistant can only be used when an appropriate API key and internet connection are available. The app does not connect to real GPS devices, buses, transport operators, passenger-counting sensors, live traffic, or a real-time public transport feed.

A real deployment would require verified route and fare data, operator permission, authorized GPS/location feeds or hardware, reliable communications, privacy safeguards, and further testing.

## Suggested demonstration
1. Open Dashboard and show the overview.
2. Open Transport Map and observe the moving demo vehicle markers.
3. Use Journey Planner to search between Bole and Piassa.
4. Browse Routes and Fares.
5. Ask the Assistant about available routes.
6. Open Admin, add a sample stop, create a route using that stop, and restart the app to demonstrate SQLite persistence.

## Optional AI assistant setup (Windows Command Prompt)
Create a Gemini API key in Google AI Studio. Set it only in your local terminal session, then launch the app:

```bat
set GEMINI_API_KEY=your_private_key
py main.py
```

Do not paste your key into source code, screenshots, README files or GitHub. If no key is configured or the API is temporarily unavailable, the built-in offline assistant remains available.

## Upgrade notes
- Journey search treats each route as travelling in the listed stop order. Reverse-direction service is not assumed.
- Transfer, wait, travel-time and fare calculations are estimates derived from sample route values.
- Passenger occupancy changes are random-like local simulation values and are not measured.
- Analytics summarize this prototype's local data; they are not operational transport statistics.
- Fleet administration stores vehicle records in SQLite. The moving map markers remain a separate demonstration simulator.
