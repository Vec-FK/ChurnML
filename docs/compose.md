# Docker Compose : API + PostgreSQL

Local environment for ChurnML v2.0.0 (issue #30), described in `compose.yaml`.

## Services

| Service | Image | Port (host) | Healthcheck |
|---|---|---|---|
| `db` | `postgres:15` | `127.0.0.1:${POSTGRES_HOST_PORT:-5432}` | `pg_isready` |
| `api` | `${API_IMAGE}` = `ghcr.io/vec-fk/churnml-api:2.0.0-rc.1` (local build from `Dockerfile.api` until it is published) | `127.0.0.1:${API_HOST_PORT:-8000}` | `GET /health` |

- `api` starts only once `db` is **healthy** (`depends_on` with `condition: service_healthy`).
- Dedicated network: `churnml-net`. Inside it, the API reaches the database through the host name `db`.
- Persistent volume: `churnml-pgdata`. Data is stored in the `pgdata` sub-directory (`PGDATA`).
- Ports are published on `127.0.0.1` only. Both containers run with `no-new-privileges`.
- Explicit version tags only (2.0.0-rc.1, 2.0.0, 2.0.1). No secret in `compose.yaml`: values come from `.env`, which is never committed.

## Usage

```bash
cp .env.example .env            # then change POSTGRES_PASSWORD
docker compose config           # check the configuration (fails if a variable is missing)
docker compose up -d
docker compose ps               # db and api: healthy
curl http://127.0.0.1:8000/health
docker compose exec db psql -U churnml -d churnml -c "SELECT 1;"
```

Use the published GHCR image instead of a local build:

```bash
docker compose pull api
docker compose up -d --no-build
```

Stop the services (the volume is kept) or reset everything:

```bash
docker compose down             # data kept
docker compose down -v          # also removes the churnml-pgdata volume
```

## Notes

- `POSTGRES_PASSWORD` is reused in `DATABASE_URL`: avoid `@`, `:` and `/` in it, or URL-encode them.
- Loading the data into the database (`src/load_data.py`, pg-load chantier) runs from the host with `POSTGRES_HOST=localhost`, or later through the pipeline image (docker-pipeline chantier).
- Dependencies: the `/health` route comes from the api chantier (#31) and `Dockerfile.api` from the docker-api chantier (#32). Until they are merged, only the `db` service can be fully checked: `docker compose up -d db`.
