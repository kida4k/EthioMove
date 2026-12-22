# EthioMove
**Smart Public Transportation Tracking and Scheduling System — Python desktop school-project prototype**

EthioMove is a Python, Tkinter and SQLite student prototype. It can import AddisMap + DT4A GTFS 2026 bus route data through the Dandii public repository. Vehicle locations and occupancy remain simulated.

## Features
- Redesigned desktop dashboard with a dark navigation rail, clean header, status indicators, and summary cards.
- Addis Ababa geographic street map using OpenStreetMap tiles, with illustrative stop markers, a sample route line and simulated vehicle markers. (The Overview still includes a compact schematic preview.)
- Dedicated pages for journey planning, routes, fleet, fares, assistant, and data management.

- Journey planner that searches imported GTFS stop sequences (travel times are estimates).
- Route directory with bus route codes and calculated route distances where GTFS geometry is available.

- Fare information page with illustrative sample fares.
- Offline journey assistant for common questions about the sample data.
- Local username/password accounts, first-run administrator setup, passenger registration and administrator-only data management.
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

On first launch, create the administrator account. The app stores local account data and transport data in `ethiomove.db`. The Addis Ababa street map needs an internet connection to load OpenStreetMap tiles.

## Project files
- `main.py` — Tkinter interface, pages, journey planner, assistant and admin tools.
- `database.py` — SQLite database and data operations.
- `routes.py` — original sample route data (kept as a reference data file).
- `gps_simulator.py` — simulated vehicle movement.
- `map_view.py` — Tkinter OpenStreetMap view centred on Addis Ababa.
- `requirements.txt` — third-party map widget dependency.

## Important limitations
This is a school-project prototype, not a live transport service. GTFS route names, stop sequences and geometry are imported reference data. Estimated travel times are derived from distance, not official schedules. Fare data is not supplied by this import. Vehicle IDs are simulated and do not identify physical buses. Vehicle positions and passenger levels are simulated. The Live Map defaults to satellite imagery and can switch to OpenStreetMap street tiles. Its currently rendered route and stop overlays are illustrative, not a complete GTFS geometry visualization. The assistant works offline with built-in responses. Optional Gemini AI mode can be enabled by setting `GEMINI_API_KEY` before starting the app. `ETHIOMOVE_GEMINI_MODEL` can optionally select another Gemini model. Keep the key private and never commit it to GitHub. The AI assistant can only be used when an appropriate API key and internet connection are available. The app does not connect to real GPS devices, buses, transport operators, passenger-counting sensors, live traffic, or a real-time public transport feed.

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

## GTFS 2026 route import
Sign in using the administrator account created on first launch. Open **Manage data** and choose **Import GTFS 2026**. The app downloads the combined bus GTFS text files (routes, stops, trips, stop times and shapes) from the public Dandii repository and imports usable bus route records into SQLite. It creates two clearly simulated vehicle IDs per imported route (for example, `AB097-SIM-01` and `AB097-SIM-02`). This operation replaces existing local route, stop and vehicle records, so confirm the prompt only when you intend to replace them.

Attribution: AddisMap + Digital Transport for Africa (DT4A), GTFS 2026, accessed through Dandii. See [Dandii GTFS 2026](https://github.com/rabira-hierpa/dandii/tree/main/data/gtfs-2026). The upstream GTFS feed may have terms separate from Dandii's software license; review those terms before redistributing the data.
