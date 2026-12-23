# EthioMove Web Version

This is a separate Flask web interface on the `web-version` branch. It does not replace the Python/Tkinter desktop app.

## Run on Windows

1. Install dependencies:

```cmd
py -m pip install -r requirements.txt
py -m pip install -r requirements-web.txt
```

2. Ensure the existing local GTFS import has been completed by the desktop app, or place the GTFS data in the documented folder so the shared SQLite database contains the network.

3. Start the web server:

```cmd
py web_app.py
```

4. Open http://127.0.0.1:5000 in your browser and sign in using the same local account created for the desktop app.

The web app uses the existing `ethiomove.db` and authentication verification. Keep the web server on your own computer for this prototype. Before any public deployment, configure a strong `ETHIOMOVE_SESSION_SECRET`, use HTTPS, add CSRF protection, rate limiting and production-grade deployment settings.

## Included

- Responsive dashboard and navigation
- Routes directory and stops list
- Journey planner (up to two transfers)
- Fleet view with clearly simulated movement/occupancy
- OpenStreetMap view with GTFS route shapes where available
- Fare guide, summary analytics and offline assistant

All vehicle positions and passenger occupancy are simulated, not live. Fares and travel-time estimates are not official. The browser map requires internet access for map tiles and Leaflet assets.
