# Music School Booking System

A small booking system for a music school, built as the semester project of the course
*Formal Techniques of Data Modelling*. Students book lessons with teachers in rooms, cancel them
and pay for lessons that have taken place. The same data are stored in a relational database
(PostgreSQL) and in a graph database (Neo4j), and the whole system starts with one Docker Compose
command.

| Part | Technology |
|---|---|
| Web page | HTML and JavaScript, served by nginx 1.27 |
| REST API | Python 3.12, FastAPI, SQLAlchemy 2.0 (ORM) |
| Relational database | PostgreSQL 16 |
| Graph database | Neo4j 5 |
| Deployment | Docker Compose: 4 containers, 2 networks |

## Quick start

### 1. Install the prerequisites

- **Docker Desktop** (Windows, macOS) or **Docker Engine with the Compose plugin** (Linux), see
  <https://docs.docker.com/get-docker/>. Start Docker, then check that `docker compose version`
  prints version 2 or newer. Note the space: the old `docker-compose` command is not used here.
- **Git** (<https://git-scm.com/downloads>). Alternatively, download the repository as a ZIP file
  (green *Code* button on GitHub) and unpack it.
- About **2 GB** of free disk space for the Docker images, and the free ports **8080**, **7474**
  and **7687** (see [Troubleshooting](#troubleshooting) if one of them is taken).

Nothing else is needed: Python, PostgreSQL and Neo4j all run inside the containers.

### 2. Start the system

```bash
git clone https://github.com/witold-andelie/Music_School_Booking_Project.git
cd Music_School_Booking_Project
docker compose up -d
```

The first start downloads the images and builds the API image, which takes a few minutes; later
starts take seconds. On its first start PostgreSQL creates the tables and loads the sample data
by itself.

Check that the four containers `web`, `api`, `db` and `graph` are running and that `db` is
`healthy`:

```bash
docker compose ps
```

### 3. Open the web page

Go to <http://localhost:8080>. Set *Week from* to **2026-11-24** and click *Show*: the table lists
27 booked lessons. The sample data cover 1 September to 18 December 2026, so a week outside this
range stays empty until you book a lesson in it.

### 4. Load the graph database

Neo4j starts empty. Pipe the import script into it; use the line for your shell.

macOS, Linux, Git Bash or Windows Command Prompt:

```bash
docker compose exec -T graph cypher-shell -u neo4j -p musicschool < graph/01_import.cypher
```

Windows PowerShell:

```powershell
Get-Content graph/01_import.cypher | docker compose exec -T graph cypher-shell -u neo4j -p musicschool
```

The import takes a few seconds and prints nothing when it succeeds. If it reports that it cannot
connect, Neo4j is still starting: wait half a minute and run the command again.

Then open Neo4j Browser at <http://localhost:7474> and log in with the user `neo4j` and the
password `musicschool`.

## Try it out

### In the web page

1. Show the week from 2026-11-24 and click **complete** next to lesson 325 (Tuesday 24 November,
   14:00, Ema Marek with the teacher Mala). A lesson can be marked as completed only after it has
   started.
2. Under *Pay for a lesson* enter the lesson id 325, choose `card` and click *Pay*. The message
   confirms a payment of 600 CZK by card: 60 minutes at the teacher's rate of 600 CZK per hour.
3. Under *Book a lesson* book student 1, teacher 1 and room 1 at any date and time in the future.
   Send the same booking again: it is refused with `409: the room is not free at this time`.

The booking form asks for ids:

| Teacher id | Teacher | Rate (CZK per hour) |
|---|---|---|
| 1 | Jana Mala | 600 |
| 2 | Pavel Zeman | 700 |
| 3 | Hana Cermak | 800 |
| 4 | Marie Kolar | 550 |
| 5 | Milan Urban | 500 |
| 6 | Jiri Navratil | 650 |

| Room id | Room | Capacity |
|---|---|---|
| 1 | Room A | 2 |
| 2 | Room B | 2 |
| 3 | Room C | 3 |
| 4 | Room D | 4 |
| 5 | Studio | 6 |

Students have the ids 1 to 20 (1 Anna Novak, 2 Petr Svoboda, 3 Jan Novotny, ...).

### SQL queries Q1 to Q6

macOS, Linux, Git Bash or Windows Command Prompt:

```bash
docker compose exec -T db psql -U postgres -d musicschool < db/03_queries.sql
```

Windows PowerShell:

```powershell
Get-Content db/03_queries.sql | docker compose exec -T db psql -U postgres -d musicschool
```

This prints six result tables. On a freshly loaded database they are the results shown in the
project report, except for the timings in the execution plan of Q6, which change from run to run.

PostgreSQL is deliberately not reachable from your machine; only the API container connects to it.
For an interactive SQL prompt run `docker compose exec db psql -U postgres -d musicschool`
(leave it with `\q`).

### Cypher queries C1 to C6

After step 4 of the quick start, run:

```bash
docker compose exec -T graph cypher-shell -u neo4j -p musicschool --format verbose < graph/02_queries.cypher
```

```powershell
Get-Content graph/02_queries.cypher | docker compose exec -T graph cypher-shell -u neo4j -p musicschool --format verbose
```

You can also paste the queries one by one into Neo4j Browser.

### REST API

The API is reached through nginx under <http://localhost:8080/api>; the API container itself is not
published.

| Method and path | Body | What it does |
|---|---|---|
| `GET /api/schedule?start=YYYY-MM-DD` | | booked lessons of the 7 days from `start` (default: today) |
| `POST /api/lessons` | `student_id`, `teacher_id`, `room_id`, `start_time`, `duration_min` | books a lesson (status 201) |
| `POST /api/lessons/{id}/cancel` | | cancels a booked lesson that has not started yet |
| `POST /api/lessons/{id}/complete` | | marks a booked lesson that has started as completed |
| `POST /api/lessons/{id}/payment` | `method`: `card` or `cash` | pays a completed lesson that is not paid yet (status 201) |

`start_time` is a date and time without a time zone, for example `2027-03-01T16:00:00`, and must
lie in the future. `duration_min` must be 30, 45, 60 or 90. A booking is accepted only if the room,
the teacher and the student are all free at that time. When a rule is broken, the API answers
`409 Conflict` with the reason in `detail`; an unknown lesson gives `404 Not Found` and malformed
input gives `422`.

Examples for macOS, Linux and Git Bash:

```bash
curl "http://localhost:8080/api/schedule?start=2026-11-24"
curl -X POST http://localhost:8080/api/lessons -H "Content-Type: application/json" \
     -d '{"student_id": 2, "teacher_id": 3, "room_id": 2, "start_time": "2027-03-01T16:00:00", "duration_min": 60}'
```

The same in Windows PowerShell:

```powershell
Invoke-RestMethod "http://localhost:8080/api/schedule?start=2026-11-24"
Invoke-RestMethod -Method Post http://localhost:8080/api/lessons -ContentType "application/json" `
  -Body '{"student_id": 2, "teacher_id": 3, "room_id": 2, "start_time": "2027-03-01T16:00:00", "duration_min": 60}'
```

Booking and cancelling also store a notification and send the e-mail; a card payment goes through
the payment gateway. Both external systems are simulated by log messages, which you can follow
with `docker compose logs -f api`.

## Sample data

The script `db/generate_data.py` generates the sample data: 20 students, 6 teachers, 5 rooms,
428 lessons, 267 payments, 114 feedbacks and 458 notifications. The school has a fixed timetable
of 27 lessons a week from 1 September to 18 December 2026. The data are a snapshot taken on
24 November 2026: earlier lessons are completed (paid or not yet paid) or cancelled, and lessons
from 24 November on are booked. The script is deterministic, so every run gives the same files.

It writes the same data twice, as `db/02_seed.sql` for PostgreSQL and as
`graph/01_import.cypher` for Neo4j. To regenerate them, you need Python 3.10 or newer (standard
library only):

```bash
python db/generate_data.py
docker compose down -v
docker compose up -d
```

PostgreSQL runs the scripts in `db/` only when its data volume is empty, so `down -v` deletes the
old database first. Afterwards load the graph database again (step 4 of the quick start).

## How it fits together

![Deployment diagram](diagrams/07_deployment.svg)

| Container | Image | Role | Port on your machine |
|---|---|---|---|
| `web` | nginx:1.27-alpine | serves `web/index.html` and forwards `/api/` to the API | 8080 |
| `api` | built from `app/` | FastAPI REST API; reads and writes PostgreSQL through SQLAlchemy | none |
| `db` | postgres:16 | relational database, initialised from `db/01_schema.sql` and `db/02_seed.sql` | none |
| `graph` | neo4j:5 | graph database for analytics and recommendations | 7474 (Browser), 7687 (Bolt) |

`web` and `api` share the network `frontnet`; `api`, `db` and `graph` share the network `backnet`,
so the browser never talks to a database directly. The data are kept in the Docker volumes
`pgdata` and `neo4jdata`.

The credentials are meant for local development only:

| Database | User | Password | Database name |
|---|---|---|---|
| PostgreSQL | `postgres` | `postgres` | `musicschool` |
| Neo4j | `neo4j` | `musicschool` | |

## Repository layout

```text
app/                 REST API
  main.py              endpoints (controllers)
  services.py          business rules: booking, cancelling, completing, paying
  repositories.py      data access
  models.py            ORM entities
  Dockerfile           image of the api container
db/                  relational database
  01_schema.sql        tables, constraints and indexes
  02_seed.sql          sample data (generated)
  03_queries.sql       SQL queries Q1 to Q6
  generate_data.py     generator of the sample data
graph/               graph database
  01_import.cypher     graph data (generated)
  02_queries.cypher    Cypher queries C1 to C6
web/
  index.html           the web page
  nginx.conf           web server configuration and /api proxy
diagrams/            UML and data model diagrams: Graphviz sources (.dot) and images (.svg)
docker-compose.yml   the four containers, their networks and volumes
```

## Diagrams

| Diagram | Image |
|---|---|
| Use case diagram | [01_use_case.svg](diagrams/01_use_case.svg) |
| Domain class diagram | [02_domain_class.svg](diagrams/02_domain_class.svg) |
| Component diagram | [03_component.svg](diagrams/03_component.svg) |
| Design class diagram | [04_design_class.svg](diagrams/04_design_class.svg) |
| Activity diagram: book a lesson | [05_activity_book_lesson.svg](diagrams/05_activity_book_lesson.svg) |
| State machine diagram: lesson | [06_state_machine_lesson.svg](diagrams/06_state_machine_lesson.svg) |
| Deployment diagram | [07_deployment.svg](diagrams/07_deployment.svg) |
| Entity-relationship diagram (PostgreSQL) | [08_erd.svg](diagrams/08_erd.svg) |
| Graph data model (Neo4j) | [09_graph_model.svg](diagrams/09_graph_model.svg) |

The images were rendered with Graphviz 14. To render a diagram again, install Graphviz
(<https://graphviz.org/download/>) and run, for example:

```bash
dot -Tsvg diagrams/01_use_case.dot -o diagrams/01_use_case.svg
```

Other Graphviz versions may place some nodes differently.

## Stop, restart and reset

| Command | Effect |
|---|---|
| `docker compose stop` | stops the containers and keeps everything |
| `docker compose up -d` | starts the system again |
| `docker compose down` | removes the containers and networks but keeps the data |
| `docker compose down -v` | also deletes both databases; the next start loads fresh sample data (load the graph again) |

After changing the Python code, rebuild the API with `docker compose up -d --build`. Changes to
`web/index.html` appear after a browser refresh; after changing `web/nginx.conf` run
`docker compose restart web`.

## Troubleshooting

| Problem | Solution |
|---|---|
| `Cannot connect to the Docker daemon` or `error during connect` | Docker is not running. Start Docker Desktop and wait until it reports that it is running. |
| `port is already allocated` or `Bind for 0.0.0.0:8080 failed` | Another program uses the port. Stop it, or use another port as described below. |
| `The '<' operator is reserved for future use` | You are in PowerShell: use the `Get-Content ... \|` variant of the command. |
| The import into Neo4j cannot connect | Neo4j is still starting. Wait half a minute and try again; it is ready when `docker compose logs graph` shows `Started.` |
| Neo4j reports an authentication failure | The Neo4j volume was created with another password. Run `docker compose down -v` and start again. |
| The web page shows `502 Bad Gateway` | The API is not running. Look at `docker compose ps` and `docker compose logs api`. |
| The week in the web page is empty | Booked sample lessons exist from 2026-11-24 to 2026-12-18; choose a week in this range. |
| Changes to `db/01_schema.sql` or `db/02_seed.sql` have no effect | These scripts run only on an empty database: `docker compose down -v`, then `docker compose up -d`. |

To use another port for the web page, create a file named `docker-compose.override.yml` next to
`docker-compose.yml`. Docker Compose reads it automatically; the `!override` tag needs Docker
Compose 2.24.4 or newer.

```yaml
services:
  web:
    ports: !override
      - "8081:80"
```

Run `docker compose up -d` again and open <http://localhost:8081>. The Neo4j ports can be moved the
same way in the `graph` service; keep the container ports 7474 and 7687 on the right-hand side.

## License

Apache License 2.0, see [LICENSE](LICENSE).
