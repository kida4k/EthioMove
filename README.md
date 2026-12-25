# EthioMove — Desktop Edition

**Smart public-transport planning and information for Addis Ababa.**

EthioMove is a Python desktop school-project prototype. It imports a selected set of Addis Ababa bus routes from the included GTFS 2026 feed, provides journey planning and estimated fares, and demonstrates vehicle movement with a local simulator.

## Features

- Desktop interface built with Python, Tkinter and CustomTkinter.
- Local username/password accounts, passenger registration and first-run administrator setup.
- Administrator-only data management.
- GTFS 2026 route and stop import (up to 60 selected bus route directions).
- Journey planning using the imported stop sequences.
- Route directory, distance-based fare estimates and network analytics.
- Addis Ababa map view using OpenStreetMap tiles.
- Simulated fleet movement and passenger occupancy.
- Journey assistant with an optional Groq AI connection and built-in offline fallback.
- SQLite storage for local accounts and application data.

## Requirements

- Windows 10 or 11.
- Python 3.10 or newer with Tcl/Tk included.
- Internet connection for map tiles and optional Groq AI. Core route browsing and offline assistant features work locally after setup.

## Install and run (Windows)

Open **Command Prompt** in the project folder and run:

```bat
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py main.py
```

On the first launch, create the administrator account. After that, sign in with the account you created. The app creates `ethiomove.db` locally; it is not included in the repository.

If the `py` command is unavailable, install Python from the official Python website and enable the option to add Python to PATH. Ensure the installation includes Tcl/Tk.

## Optional Groq AI assistant

The assistant works offline by default. To enable Groq AI, create an API key in your own Groq account and set it in the terminal before starting EthioMove. **Never paste the key into source code, screenshots, chat, README files or GitHub.**

**Command Prompt (CMD):**

```bat
set GROQ_API_KEY=your_private_key
set ETHIOMOVE_GROQ_MODEL=openai/gpt-oss-120b
py main.py
```

**PowerShell:**

```powershell
$env:GROQ_API_KEY = "your_private_key"
$env:ETHIOMOVE_GROQ_MODEL = "openai/gpt-oss-120b"
py main.py
```

These commands set the variables only for the current terminal session. If no key is set, the Groq package is missing, the network is unavailable, or the service returns an error, EthioMove falls back to its built-in offline assistant. The model can be changed with `ETHIOMOVE_GROQ_MODEL` if the selected model is unavailable in your Groq account.

The AI assistant receives local route and stop information to answer transport questions. Do not use it as a live arrival or vehicle-tracking service.

## Project files

| File or folder | Purpose |
|---|---|
| `main.py` | Desktop interface, login-to-dashboard startup, pages and assistant chat UI |
| `my_ai_app.py` | Groq assistant and offline fallback |
| `mobility.py` | Journey search, simulated passenger capacity and analytics |
| `auth.py` | Local account registration, password verification and administrator setup |
| `database.py` | SQLite storage and transport data operations |
| `gtfs_importer.py` | Imports GTFS routes, stops, trips, stop times and route geometry |
| `gps_simulator.py` | Simulated vehicle movement |
| `map_view.py` | Addis Ababa map widget |
| `Data/gtfs/` | GTFS source files used by the importer |
| `requirements.txt` | Third-party Python packages |

## Data sources and limitations

The route feed is attributed to **AddisMap + Digital Transport for Africa (DT4A), GTFS 2026, accessed through Dandii**. See the [Dandii GTFS 2026 source](https://github.com/rabira-hierpa/dandii/tree/main/data/gtfs-2026). Review the upstream data terms before redistributing the feed.

This is a student prototype, not a live transport service:

- The project imports up to 60 selected GTFS bus route directions.
- Route times are estimates derived from the feed or route distance; they are not a live timetable.
- ETB fares are distance-based estimates, not official operator prices.
- Vehicle identifiers, positions and passenger occupancy are simulated.
- The map requires an internet connection to load OpenStreetMap tiles. Map overlays are illustrative and may not show complete route geometry.
- The app does not connect to real buses, GPS hardware, operators, passenger-counting sensors or live traffic feeds.

A production service would require verified route and fare information, operator authorization, real-time data agreements, privacy safeguards and extensive testing.

## Suggested demonstration

1. Launch EthioMove and create the first administrator account.
2. Sign in and show the Overview dashboard.
3. Open Live map and explain that vehicle markers are simulated.
4. Use Plan a trip to search between two imported stops.
5. Browse Routes and Fares and explain that fare values are estimates.
6. Ask the Journey assistant about a route or stop. Demonstrate offline mode first; optionally enable Groq AI using a private local environment variable.
7. If presenting administrator features, open Manage data and demonstrate the local database tools.

## Troubleshooting

- **`No module named customtkinter` or `tkintermapview`:** run `py -m pip install -r requirements.txt`.
- **`No module named groq`:** reinstall requirements. The offline assistant remains available without Groq.
- **The map is blank:** check internet access; the map uses online OpenStreetMap tiles.
- **AI does not connect:** verify that `GROQ_API_KEY` is set in the same terminal used to run `py main.py`, check the model ID and internet connection, and try again. Do not share the key when asking for help.
- **Startup or page error:** inspect `startup_error.txt` in the project folder and share the diagnostic text only after removing personal information.

## Local files and privacy

The SQLite database (`ethiomove.db`), Python cache files, local environment files and diagnostic logs are generated on the computer and should not be committed to GitHub. Keep API keys private.
