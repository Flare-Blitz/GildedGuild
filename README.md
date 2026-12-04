# GildedGuild
This is a repository housing the code for the GildedGuild Senior Design Project. This is a web application that allows users to play a game inspired by Spledor, digitally. It also features playing against bots trained through reinforcement learning.

Many games are often reliant on online opponents to provide someone with a good challenge, but someone is not always able to commit to playing against a random person and have to play against bots. The problem with bots is that many are poorly made and aren't very enjoyable to play against. Even when the bots are high quality, the only difference between the bots is how good they are at the game, which isn't very enjoyable.

Gilded Guild has trained 5 bots using PyTorch Reinforcement learning, in order to create bots that would be fun to play against. They all have a different object, like Quentin, who takes risky plays to win quickly, or Johnny, who tries to tries to set up a big combo victory.

## Web Application
- View the completed site here: https://gilded-guild.vercel.app/login

The production frontend is hosted on Vercel, and its MySQL-compatible
production database is hosted in TiDB Cloud Serverless. The Next.js server
connects to TiDB using deployment environment variables; database credentials
and queries are kept server-side. Local development uses the Docker Compose
MySQL service described below.

## Play Game against Machine Bots

Until the Unity game is complete, if you want to play against bots, you will have
to do it through the PyGame application. See the Run the Pygame test client section.

## Getting Started:

### Requirements
- Git
- Docker
- Docker Compose

#### Frontend Requirements
- Node.js 20.9 or later and npm (CI uses Node.js 20; Docker Compose uses Node.js 24)
- npm

#### Machine Learning Python File Requirements
- Python 3.10 (the version used by CI)
- pip and the packages listed in `machine_learning/python_requirements.txt`:
  - `numpy`
  - `torch`
  - `pytest`
  - `pylint`
  - `matplotlib`
  - `pygame-ce`

#### Gilded_Guild_Alpha Requirements
- Unity Hub
- Unity 6000.1.12f1

#### Additional Frontend Dependencies
The frontend's direct runtime dependencies include UI components and styling, theme support, icons, and integration with authentication, MySQL, and the Unity WebGL client:
- `@chakra-ui/react`, `@emotion/cache`, and `@emotion/react` for UI components and styling
- `bcryptjs` for password hashing and verification
- `iron-session` for authenticated session management
- `mysql2` for MySQL connectivity from Next.js server routes
- `next-themes` for theme support
- `react-icons` for icons
- `react-unity-webgl` for embedding and controlling the Unity game client

The frontend uses Next.js, React, and React DOM. Its development tools include TypeScript, ESLint, Tailwind CSS, and PostCSS; npm installs these from `frontend/package-lock.json`.

### Open the Frontend and MySQL Database

The frontend runs in Next.js and connects to MySQL through server actions used
for login and registration. Docker Compose starts both services.

#### Environment Setup

Create a root `.env` file beside `docker-compose.yml`:

```env
MYSQL_ROOT_PASSWORD=your_mysql_password
```

Create the frontend environment file from the committed template:

```bash
cp frontend/.env.example frontend/.env.local
```

Verify `frontend/.env.local` contains:

```env
DB_HOST=mysql
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=GildedGuildDatabase
DB_PORT=3306
DB_SSL=false
SESSION_SECRET=your_example_secret
```

The two password values must match. Do not commit either `.env` or
`frontend/.env.local`.

For the production TiDB Cloud Serverless database, configure the connection
values as environment variables in the Vercel project and set `DB_SSL=true`.
Leave it `false` for the local Docker MySQL service.

#### SQL Database Initialization

The file `Database Backend/GildedGuildDatabase.sql` creates the `GildedGuildDatabase` database,
creates the `users` table, and inserts sample users using MySQL-compatible
`SHA2` hashing. Docker mounts this file into MySQL's initialization directory,
so it runs automatically when the MySQL volume is created for the first time.

#### Frontend and Database Connection

Login and registration use Next.js server actions that connect to MySQL with
the values from `frontend/.env.local`. The connection flow is:
```text
Browser form -> Next.js server action -> mysql2 -> MySQL container
```

The browser does not connect directly to MySQL; database credentials and queries
remain on the server.

#### Run the Updated Frontend

From the repository root, run:

```bash
docker compose up
```

Open the frontend at [http://localhost:3000](http://localhost:3000).

Stop the services with:

```bash
docker compose down
```

To recreate the development database and rerun the SQL initialization script:

```bash
docker compose down -v
docker compose up
```

The `-v` option deletes the existing MySQL data volume.

### Machine Learning Gymnasium

The machine_learning folder features all of the code used to train bots to play
the GildedGuild game

#### Install dependencies:
- python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r machine_learning/python_requirements.txt

#### Run the Pygame test client

From the repository root, run:

```bash
python -m machine_learning.pygame.pygame_game
```

The lobby lets you play a game using the gymnasium infastructure, it lets you pick the target score, and the bots to play against, as well as whether to play the game or run evaluation games.

#### Play a preset game against Timmy, Spike, and Johnny
from root directory
- python -m machine_learning.main

### Train an agent
- Agent files: agent_timmy, agent_steve, agent_johnny, agent_spike, agent_quentin
python -m machine_learning.agents."REPLACE_WITH_AGENT_FILE"

## Architecture Overview

The repository is organized into four areas: the frontend, backend, Unity code, and machine learning training environment.

### Frontend

The frontend is an App Router Next.js application built with TypeScript and React.

- `frontend/app/` contains the home, login, registration, and game pages, as well as server actions, session utilities, and data-access helpers.
- Login, registration, guest access, and logout are handled by Next.js server actions. `iron-session` seals the user ID, username, email, and login state into a cookie; the cookie is HTTP-only, secure in production, and expires after seven days. The session secret is configured with `SESSION_SECRET`.
- Registration hashes passwords with `bcryptjs` before storing them. Login uses `bcryptjs.compare` to verify the submitted password against the stored hash; plaintext passwords are not stored.
- Login and registration server actions use `mysql2` to access MySQL; database credentials are read from the frontend environment.
- The game page embeds the WebGL build in `frontend/public/WebGL Build/` and uses `react-unity-webgl` to pass player information to Unity.
- The UI uses Chakra UI and Emotion, with theme and icon support from `next-themes` and `react-icons`.
- Docker Compose runs the frontend in the Node.js 24 container. The frontend package manifest and lockfile define its runtime and development dependencies.

### Database Backend

`Database Backend/GildedGuildDatabase.sql` creates the `GildedGuildDatabase` schema and its `parents`, `users`, `bot`, `gamestats`, and `participants` tables, including their keys and relationships. It also inserts sample development records.

Docker Compose starts MySQL 8.4 and mounts this SQL file into MySQL's initialization directory. MySQL runs it when initializing a new data volume; the named `mysql_data` volume preserves database contents between container runs. The frontend connects to the database through server-side Next.js code using the values in `frontend/.env.local`, based on `frontend/.env.example`.

The `users.password` column stores the password hash created by `bcryptjs` during registration; the login server action reads that hash and verifies it with `bcryptjs.compare`. Authentication session data is managed separately by `iron-session` in the protected cookie, not in a database session table. The sample user passwords inserted by the initial SQL script use SHA2 rather than bcrypt, so those seeded accounts will not pass the app's bcrypt login check; register a new account when testing local authentication.

You can view the database schema at Documentaion -> ERD Diagram.png

### Gilded_Guild_Alpha

The Unity project remains the game client and gameplay foundation for the system.

- The project under `Gilded_Guild_Alpha` contains the Unity scenes, scripts, and assets used for the game itself.
- The current structure supports lobby and gameplay screens, with networking and game logic organized under the Unity `Assets` folder.
- The game is designed to be embedded into the web frontend for a browser-based experience, while still being developed as a full Unity project.

### Machine Learning

The `machine_learning` package contains the Python game simulation, agent implementations, saved model files, evaluation outputs, and tests.

- `machine_learning/main.py` runs a preset game with the Timmy, Spike, and Johnny policies.
- `machine_learning/game_files/` contains the internal logic for running the gymnasium to train the agents, including all object definitions required to play GildedGuild
- `machine_learning/agents/` contains the individual agent entry points and shared policy, model, and state-encoding code.
- `machine_learning/agents/model/` stores the PyTorch `.pth` weights loaded by the policies; `machine_learning/agents/onnx_model/` contains ONNX model files, which are used for getting the model data in the Unity application.
- `machine_learning/agents/model_evaluation/` contains the code used to evaluate the models, and the resulting graphs generated.
- `machine_learning/tests/` contains the Python test suite for game and agent behavior. Dependencies are listed in `machine_learning/python_requirements.txt`.

#### Model objectives and play styles

| Model | Objective | How it plays |
| --- | --- | --- |
| Timmy | Provide a simple baseline bot that learns from random opponents rather than focusing on a high win rate. | Plays straightforwardly, serving as the beginner model and training baseline for the other agents. |
| Spike | Maximize win rate, with targets of 60%, 50%, and 40% against Timmy in two-, three-, and four-player games. | Focuses on winning above other goals, without a specific target for game length or final-turn points. |
| Steve | Win while making games last about three turns longer than games played only by Timmy models. | Stalls for a late-game win and tries to slow opponents' progress. |
| Johnny | Win with a high point total on the final turn. | Sets up a large, flashy final turn instead of trying to win as quickly as possible. |
| Quentin | Win in as few turns as possible, aiming for about two turns faster than Timmy on average. | Takes risks and generally focuses on its own path to victory rather than responding to opponents. |

#### Model evaluation results

The graphs below compare the models against model combinations and random
bots.

<table>
  <tr>
    <td align="center"><img src="machine_learning/agents/model_evaluation/Graphs/All%20Models%20vs%20Model%20Combinations.png" width="260" alt="All models versus model combinations"><br><sub>All models vs. model combinations</sub></td>
    <td align="center"><img src="machine_learning/agents/model_evaluation/Graphs/All%20Models%20vs%20Random%20Bots.png" width="260" alt="All models versus random bots"><br><sub>All models vs. random bots</sub></td>
    <td align="center"><img src="machine_learning/agents/model_evaluation/Graphs/Average%20Turn%20Count%20vs.%20Model%20Combinations.png" width="260" alt="Average turn count versus model combinations"><br><sub>Average turn count vs. model combinations</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="machine_learning/agents/model_evaluation/Graphs/Average%20Turn%20Count%20vs.%20Random%20Bots.png" width="260" alt="Average turn count versus random bots"><br><sub>Average turn count vs. random bots</sub></td>
    <td align="center"><img src="machine_learning/agents/model_evaluation/Graphs/Final%20Turn%20Points%20Average%20vs.%20Model%20Combinations.png" width="260" alt="Final turn points average versus model combinations"><br><sub>Final turn points average vs. model combinations</sub></td>
    <td align="center"><img src="machine_learning/agents/model_evaluation/Graphs/Final%20Turn%20Points%20Average%20vs.%20Random%20Bots.png" width="260" alt="Final turn points average versus random bots"><br><sub>Final turn points average vs. random bots</sub></td>
  </tr>
</table>

#### Pygame test client

`machine_learning/pygame/pygame_game.py` provides a graphical interface for
testing the Python game simulation (the project's "gymnasium") and its bot
policies. `BotLobby` selects bots and the target score; `PygameGame` renders
the board and handles player input. Both use the shared `Game` engine in
`machine_learning/game_files/game.py`, which uses the board, players, and rules
defined in `machine_learning/game_files/components.py`. Trained bots choose
moves through the shared policy code in `machine_learning/agents/`.

This is a development and testing interface for the Python simulation, not a
separate game engine or the Unity/web client.

### Documentation
- `AI_USAGE_LOG.md` contains all prompts to generative AI that were directly used to help create this project
- `DeveloperGuide.md` provides additional notes for how to utilize the codeabase
- `ERD Diagram` contains the original database concept
- `UPDATED ERD Diagram` contains the current Entity Relationship Diagram
- `ML_STATE_ENCODING` outlines what the output of the encode_board function in the machine_learning gymnasium represents. It outlines what each value of the tensor corresponds to in the current board state.

## .github
Contains github actions to be performed for every pull request, currently it contains:
- ESLint check (including light Cypress E2E testing)
- Pylint python syntax
- Pytest python test cases
- TruffleHog security scanning

## Contributions
<table>
  <thead>
    <th>Jackson Keeler</th>
    <th>Derek Poss</th>
  </thead>
  <tbody>
    <tr>
      <td>Manage Git Repo</td>
      <td>Design Database</td>
    </tr>
    <tr>
      <td>Create ML Gymnasium</td>
      <td>Create Unity Game</td>
    </tr>
    <tr>
      <td>Created Reinforcement Learning Agents</td>
      <td>Export Unity game as WebGL</td>
    </tr>
    <tr>
      <td>Created Python Unit Tests</td>
      <td></td>
    </tr>
    <tr>
      <td>Created Frontend and Backend systems</td>
      <td></td>
    </tr><tr>
      <td>Created Frontend and Backend systems</td>
      <td></td>
    </tr>
    <tr>
      <td>Added React unit tests</td>
      <td></td>
    </tr>
  </tbody>
</table>
