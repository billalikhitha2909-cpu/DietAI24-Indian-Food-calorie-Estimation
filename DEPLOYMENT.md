# Render + Docker deployment

This setup deploys two Render services from the root `render.yaml` Blueprint:

- `dietai24-api`: FastAPI built from the root Dockerfile.
- `dietai24-frontend`: React/Vite built and hosted as a Render Static Site.

The frontend API origin is linked to the API service by the Blueprint. React Router deep links are rewritten to `index.html`.

## Deploy with Render Blueprint

1. Push this repository to a Git provider connected to Render.
2. In Render, create a **New Blueprint Instance** and select the repository.
3. When prompted for `GEMINI_API_KEY`, enter the key from your local `backend/.env`. Do not commit the real key.
4. When prompted for `FRONTEND_ORIGINS`, enter the frontend's public origin, for example `https://dietai24-frontend.onrender.com` (no trailing slash). If Render assigns a different hostname, use that exact origin.
5. Apply the Blueprint. Wait for both services to finish deploying.
6. Open the static-site URL. Test login, food search, dashboard, and Gemini recognition.

The Blueprint generates `JWT_SECRET`, enables Secure cookies, and disables local CLIP in the hosted API. Gemini recognition remains available. Local CLIP is disabled to avoid packaging/downloading the large PyTorch model for this small demo deployment.

## SQLite persistence

The default Blueprint uses Render's free web-service plan without a disk. Render's filesystem is ephemeral, so accounts and meal logs written to SQLite can be lost when the service restarts or redeploys. The catalog is reseeded at startup.

For persistent SQLite data, attach a Render persistent disk to the API service (Render currently requires a paid web service for persistent disks), mount it at `/var/data`, and add this environment variable:

```text
DATABASE_PATH=/var/data/food_calorie.db
```

A disk-backed service is limited to one instance and disk-backed deploys do not have zero-downtime swaps. For a larger production deployment, migrate the SQLite repository to a managed database such as PostgreSQL instead. See [Render persistent disk limits](https://render.com/docs/disks).

## Run the Docker API locally

If `backend/.env` does not exist, copy `backend/.env.example` to that path. Add your Gemini key only if it is not already set. Then run:

```powershell
docker compose up --build
```

The API will be available at `http://localhost:8081`; the database persists under `instance/`. Start Vite separately with `cd frontend; npm run dev`. Compose uses a local-only JWT secret; Render generates a separate secret for the deployed service.

## Render references

- [Render Docker services and Blueprint fields](https://render.com/docs/blueprint-spec)
- [Render static sites](https://render.com/docs/static-sites)
- [Render redirects and rewrites](https://render.com/docs/redirects-rewrites)
- [Render environment variables](https://render.com/docs/environment-variables)
- [Render persistent disks](https://render.com/docs/disks)
