# Deploy EthioMove on Render

This web app is in the `web-version` branch. The Tkinter desktop application on `main` is unchanged.

## Deploy with Render Blueprint

1. Push/confirm the `web-version` branch on GitHub.
2. In Render, choose **New + → Blueprint** and connect `kida4k/EthioMove`.
3. Select the `web-version` branch and let Render read `render.yaml`.
4. Before creating the service, provide these secret environment values when prompted:
   - `ETHIOMOVE_ADMIN_USERNAME`: initial administrator username
   - `ETHIOMOVE_ADMIN_PASSWORD`: strong password (at least 8 characters)
   - `ETHIOMOVE_ADMIN_EMAIL`: administrator email
   - `ETHIOMOVE_ADMIN_PHONE`: administrator contact
5. Render generates `ETHIOMOVE_SESSION_SECRET`. Keep it secret.
6. Deploy and open the generated `onrender.com` URL.

The Blueprint uses a Starter web service and a 1 GB persistent disk mounted at `/var/data`. The SQLite database is stored at `/var/data/ethiomove.db`, so accounts and admin edits survive redeploys/restarts. Persistent disks require a paid Render service; a free ephemeral service must not be used for this SQLite database.

## GTFS data

The server will import GTFS automatically on first startup only if the combined feed exists in the repository at `data/gtfs-2026/combined`. The current branch does not bundle the feed. Without it, the app starts with the small demonstration network created by the database module.

Before committing or redistributing the GTFS files, verify the feed's upstream licence and attribution requirements. Do not upload a large feed unless its terms permit it. If you add the permitted feed, preserve the expected directory structure.

## Important

- The current local SQLite database and local desktop account are not automatically uploaded to Render. Create the initial admin through the environment variables above.
- Public passenger registration is available in the web login screen.
- Bus locations and occupancy are simulated, not live GPS or measured passenger counts.
- Fare and travel-time values are estimates, not official operator data.
- Use HTTPS (Render provides it), keep secrets private, and do not publish admin passwords.
- For a larger public deployment, move from SQLite to a managed PostgreSQL database and add CSRF protection, rate limiting, backups and monitoring.
