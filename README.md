# EthioMove
**Smart Public Transportation Tracking and Scheduling System — desktop prototype**

EthioMove is a Python/Tkinter demonstration of a possible public-transport information system.

## Current prototype
- Tkinter desktop dashboard.
- Sample Addis Ababa stops and route suggestions.
- Illustrative journey and waiting-time values.
- Three animated demo vehicles on a schematic route line.
- Sample passenger-capacity labels.

## Important limitation
This version runs entirely on sample data. Vehicle positions are simulated; it does not connect to GPS devices, buses, transport operators, passenger-counting sensors, or live traffic feeds. Waiting times, journey times, and passenger levels are examples, not real predictions.

## Run on Windows
1. Install Python 3.
2. Open Command Prompt in this folder.
3. Run:

```bash
py main.py
```

The application uses Python's standard library; no additional pip packages are required.

## Project files
- `main.py` — Tkinter application and dashboard.
- `routes.py` — sample stops and routes.
- `gps_simulator.py` — simulated moving vehicle positions.

## Future development
A real deployment would require permission from transport operators, GPS hardware or authorized location feeds, reliable communications, validated route data, and privacy safeguards.
