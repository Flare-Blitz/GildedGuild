# Developer Guide

This guide covers running the Unity game, the web application and its local
database, and the Python game and machine-learning tools. The production web
frontend is hosted on Vercel and uses a MySQL-compatible database hosted by
TiDB Cloud Serverless. Local development uses Docker Compose and MySQL.

## Prerequisites

- Git
- Docker Desktop with Docker Compose
- Unity Hub and Unity Editor `6000.1.12f1` to run the Unity project
- Python 3.10 and pip to run the machine-learning tools
- Node.js 20.9 or later and npm only if running the frontend outside Docker
  (Docker Compose uses Node.js 24)

## Run the game in Unity

1. In Unity Hub, install Unity Editor `6000.1.12f1`.
2. Add the `Gilded_Guild_Alpha` folder from this repository as a Unity project
   and open it. Wait for Unity to finish importing the project.
3. Open `Assets/Scenes/Lobby.unity` in the Project window.
4. Press **Play** to run the game in the Editor.

The `GameScreen` scene is also included in the project's build settings. The
web application embeds the checked-in Unity WebGL build from
`frontend/public/WebGL Build/`; running the web application is described
below.

## Run the frontend and local MySQL database

The recommended local setup runs both services with Docker Compose from the
repository root.

### Configure environment files

Create `.env` beside `docker-compose.yml`:

```env
MYSQL_ROOT_PASSWORD=choose_a_local_password
```

Create the frontend environment file:

```bash
cp frontend/.env.example frontend/.env.local
```

Set `frontend/.env.local` to use the Compose MySQL service. Replace the
password and session-secret placeholders with local values; the database
password must match `MYSQL_ROOT_PASSWORD`.

```env
DB_HOST=mysql
DB_USER=root
DB_PASSWORD=choose_a_local_password
DB_NAME=GildedGuildDatabase
DB_PORT=3306
DB_SSL=false
SESSION_SECRET=choose_a_long_random_secret
```

Do not commit `.env` or `frontend/.env.local`.

### Start the services

From the repository root, run:

```bash
docker compose up
```

Open [http://localhost:3000](http://localhost:3000). Docker Compose starts
MySQL 8.4 and the Next.js frontend; the frontend's server-side actions connect
to MySQL, so browser code does not receive database credentials. Stop the
services with `Ctrl+C`, or run `docker compose down` from another terminal.

### Run the frontend directly with Node.js (optional)

Start the local database with Docker Compose, then in `frontend/.env.local`
set `DB_HOST=localhost` (the Compose service publishes MySQL on port 3306).
Install and start the frontend:

```bash
cd frontend
npm ci
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). Do not start the Docker
frontend and this local Node.js frontend at the same time; both use port 3000.

## Update the database

`Database Backend/GildedGuildDatabase.sql` defines the initial schema and
development seed data. Docker runs it automatically only when it creates a
new MySQL data volume. Editing this file and restarting Compose will not apply
the changes to an already-initialized database.

For a local database that contains data you want to keep:

1. Make the schema or data change in a targeted SQL migration; do not rely on
   rerunning the full initialization script, which includes seed inserts.
2. Start the MySQL service with `docker compose up -d mysql`.
3. Connect to the local database:

   ```bash
   docker compose exec mysql mysql -uroot -p GildedGuildDatabase
   ```

4. Enter the `MYSQL_ROOT_PASSWORD` from the root `.env`, apply the migration
   statements, then type `exit`.
5. Test the frontend against the updated local database.

If the local database is disposable and you want to recreate it from the
initialization script, run:

```bash
docker compose down -v
docker compose up
```

**Warning:** `docker compose down -v` deletes the local MySQL data volume,
including all data stored in it.

### Apply database changes to production TiDB

Local MySQL and production TiDB are separate databases. Changes to
`GildedGuildDatabase.sql`, the local database, or the Vercel frontend do not
automatically update TiDB. Whenever a schema or required data change is made,
manually apply the corresponding SQL migration to the production database
using the TiDB Cloud SQL Editor (or your approved TiDB database client), and
verify that it targets the correct production cluster and database. Do this
in addition to applying and testing the change locally; deploy application
code that depends on the change only after the production database is updated.

The Vercel project must have its own database connection environment variables
(`DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, and `DB_PORT`), plus
`DB_SSL=true` and a production `SESSION_SECRET`. Set these in Vercel's project
environment settings, not in source control. Do not use the local Compose
value `DB_HOST=mysql` in Vercel.

## Run the Python game and machine-learning tools

From the repository root, create and activate a virtual environment, then
install the Python dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r machine_learning/python_requirements.txt
```

On Windows PowerShell, activate the environment with
`.venv\Scripts\Activate.ps1`.

- Run the Pygame test client and choose the game mode and bots in its lobby:

  ```bash
  python -m machine_learning.pygame.pygame_game
  ```

- Run a preset game against the Timmy, Spike, and Johnny policies:

  ```bash
  python -m machine_learning.main
  ```

- Train an agent by running its module. For example:

  ```bash
  python -m machine_learning.agents.agent_timmy
  ```

  Other available agent modules are `agent_steve`, `agent_johnny`,
  `agent_spike`, and `agent_quentin`. Training can take a long time and may
  update model files.

- Run the Python tests:

  ```bash
  python -m pytest machine_learning/tests
  ```

## Project locations

- `frontend/`: Next.js web application and embedded Unity WebGL client.
- `Database Backend/GildedGuildDatabase.sql`: initial MySQL-compatible schema
  and development seed data.
- `Gilded_Guild_Alpha/`: Unity project.
- `machine_learning/`: Python game simulation, agents, models, evaluation
  code, and tests.
