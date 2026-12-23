# Local PostgreSQL Setup

Jnanakosha uses PostgreSQL 17 with the pgvector extension in a local Docker
container. The database port is bound to `127.0.0.1` and is not exposed to the
network.

## Prerequisites

- macOS with Docker Desktop installed and running.
- Docker Compose v2 (`docker compose`).
- Python 3.11 or newer for the backend.

## Configure credentials

Create a project-root `.env` file containing:

```dotenv
POSTGRES_DB=jnanakosha
POSTGRES_USER=jnanakosha
POSTGRES_PASSWORD=replace-with-a-long-random-secret
POSTGRES_PORT=5432
```

Use a unique, randomly generated password. Keep `.env` private; it is ignored by
Git. Do not put books, API keys, or database passwords in source files.

## Start and stop PostgreSQL

From the project root:

```sh
docker compose up -d
docker compose ps
docker compose down
```

The named `postgres_data` volume persists the database when the container is
stopped or recreated. Do not use `docker compose down -v` unless you intend to
permanently delete the database volume.

## Check database health

```sh
docker compose exec db pg_isready -U jnanakosha -d jnanakosha
docker compose exec db psql -U jnanakosha -d jnanakosha \
  -c 'SELECT current_database(), current_user, version();'
docker compose exec db psql -U jnanakosha -d jnanakosha \
  -c "SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';"
```

The database initialization script enables `vector` on first initialization.
If you are reusing an existing volume that predates the script, enable it
explicitly with:

```sh
docker compose exec db psql -U jnanakosha -d jnanakosha \
  -c 'CREATE EXTENSION IF NOT EXISTS vector;'
```

## Connect from Python

Install backend dependencies in a virtual environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
```

The backend reads `POSTGRES_*` values from the project-root `.env`. SQLAlchemy
builds a `postgresql+psycopg` URL without logging or hardcoding the password.

## Back up and restore

Create a custom-format backup (the destination directory is ignored by Git):

```sh
mkdir -p backups
docker compose exec -T db pg_dump -U jnanakosha -d jnanakosha -Fc \
  > backups/jnanakosha-$(date +%Y%m%d-%H%M%S).dump
```

Restore into the existing database:

```sh
docker compose exec -T db pg_restore -U jnanakosha -d jnanakosha \
  --clean --if-exists --no-owner < backups/your-backup.dump
```

Restoring with `--clean` replaces matching objects and data in the target
database. Back up the current database first and verify the backup before
restoring. Keep backup files in a secure location; they may contain personal
research material.

## Troubleshooting

- **Docker is unavailable:** Start Docker Desktop and retry `docker compose`.
- **Compose reports a missing password:** Confirm `.env` exists in the project
  root and defines `POSTGRES_PASSWORD`.
- **Port 5432 is occupied:** Set `POSTGRES_PORT` in `.env` to an available local
  port and restart the service.
- **The service is unhealthy:** Run `docker compose logs db` and
  `docker compose ps`; verify the credentials and volume state.
- **The vector extension is missing:** Run the explicit `CREATE EXTENSION`
  command above as the database owner.
- **Credentials changed after the volume was initialized:** Updating `.env`
  does not change the existing database role password. Connect using the
  current credential and update the role password in PostgreSQL, or follow a
  deliberate backup-and-reinitialize procedure. Do not delete the volume as a
  troubleshooting shortcut.
