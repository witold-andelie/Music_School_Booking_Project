# Music School Booking System

Semester project of the course *Formal Techniques of Data Modelling* (EIED5E), Czech University of
Life Sciences Prague, winter semester 2026/2027.

A small music school offers individual music lessons. Today its bookings are kept in spreadsheets
and messages, which causes double-booked rooms and forgotten payments. This project models and
builds software that digitalises the school's three business processes:

1. **Booking a lesson**: the student chooses a teacher, a room and a time, and the system checks
   that the room, the teacher and the student are free.
2. **Running the lesson**: the teacher marks the lesson as completed, and the student can rate it.
3. **Paying**: a completed lesson is paid by card through an external payment gateway, or in cash.

The system is modelled with OPM (Object-Process Methodology) and with a UML class diagram. Its data
are stored in a relational database (PostgreSQL) in third normal form. The sample data are also loaded
into a graph database (Neo4j), which answers questions about connections between people. The repository
contains the models, both databases with their queries and results, and a working application that
starts with one Docker Compose command.

## What the examination asks for

| Required | Where to find it |
|---|---|
| OPM model | [2. OPM model](#2-opm-model): [system diagram](diagrams/01_opm_sd.svg), [in-zoomed process](diagrams/02_opm_sd1.svg) |
| Class diagram with all three stereotypes | [3. Class diagram](#3-class-diagram): [diagram](diagrams/03_class_diagram.svg) |
| Table diagram and normalisation | [4. Relational database](#4-relational-database): [diagram](diagrams/04_table_diagram.svg), [schema](db/01_schema.sql) |
| SQL queries and their results | [5. SQL queries](#5-sql-queries): [queries](db/03_queries.sql), [results](db/03_queries_result.txt) |
| Cypher queries and their results | [6. Graph database and Cypher queries](#6-graph-database-and-cypher-queries): [queries](graph/02_queries.cypher), [results](graph/02_queries_result.txt) |

## Technology

| Part | Technology |
|---|---|
| Web page | HTML and JavaScript, served by nginx 1.27 |
| REST API | Python 3.12, FastAPI, SQLAlchemy 2.0 (ORM) |
| Relational database | PostgreSQL 16 |
| Graph database | Neo4j 5 |
| Deployment | Docker Compose: 4 containers, 2 networks |

## Contents

- [What the examination asks for](#what-the-examination-asks-for)
- [Quick start](#quick-start)
- [Try it out](#try-it-out)
- [Project description and methodology](#project-description-and-methodology)
  - [1. The system and its entities](#1-the-system-and-its-entities)
  - [2. OPM model](#2-opm-model)
  - [3. Class diagram](#3-class-diagram)
  - [4. Relational database](#4-relational-database)
  - [5. SQL queries](#5-sql-queries)
  - [6. Graph database and Cypher queries](#6-graph-database-and-cypher-queries)
  - [Known limitations](#known-limitations)
- [Containers and credentials](#containers-and-credentials)
- [Sample data](#sample-data)
- [Repository layout](#repository-layout)
- [Diagrams](#diagrams)
- [Stop, restart and reset](#stop-restart-and-reset)
- [Troubleshooting](#troubleshooting)
- [License](#license)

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

This prints six result tables. On a freshly loaded database they are the results in
[db/03_queries_result.txt](db/03_queries_result.txt), except for the costs and times in the execution
plan of Q6, which can differ from run to run.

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

The results are those in [graph/02_queries_result.txt](graph/02_queries_result.txt). You can also paste
the queries one by one into Neo4j Browser, which draws the result of C6 and similar queries as a graph
if you return the path itself (`RETURN p`).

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

`start_time` is the school's local time (Europe/Prague) without a time zone, for example
`2027-03-01T16:00:00`, and must lie in the future. `duration_min` must be 30, 45, 60 or 90. A booking is accepted only if the room,
the teacher and the student are all free at that time. Errors carry the reason in `detail`:

| Status | Meaning | Examples |
|---|---|---|
| `422 Unprocessable Content` | the request itself is invalid | duration not 30, 45, 60 or 90; start time in the past; unknown payment method; a student, teacher or room that does not exist; malformed JSON |
| `409 Conflict` | the request is valid, but the current state does not allow it | the room, teacher or student is not free; cancelling or completing a lesson that is not booked; paying a lesson that is not completed or already paid |
| `404 Not Found` | the lesson does not exist | `POST /api/lessons/9999/cancel` |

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

## Project description and methodology

The project has six parts. Each part applies its own methods and leaves its results in this repository:

| Part | Methods | Files |
|---|---|---|
| 1. The system and its entities | description of the business processes, list of the entities | this page |
| 2. OPM model | Object-Process Methodology (ISO 19450): system diagram, in-zooming, Object-Process Language | diagrams [01](diagrams/01_opm_sd.svg) and [02](diagrams/02_opm_sd1.svg) |
| 3. Class diagram | UML class diagram with the stereotypes «boundary», «control» and «entity» | diagram [03](diagrams/03_class_diagram.svg), `app/`, `web/` |
| 4. Relational database | table diagram, functional dependencies, normalisation up to BCNF, keys, integrity constraints, indexes | diagram [04](diagrams/04_table_diagram.svg), `db/01_schema.sql` |
| 5. SQL queries | joins, aggregation, anti-join, CTE with a window function, subquery, index and execution plan | `db/03_queries.sql`, `db/03_queries_result.txt` |
| 6. Graph database and Cypher queries | property graph modelling, graph normal forms, pattern matching, traversals and shortest paths, comparison of both databases | diagram [05](diagrams/05_graph_model.svg), `graph/` |

[Supplementary models](diagrams/supplementary/README.md) that the examination does not ask for are in a folder of
their own: use case, component, activity, state machine and deployment diagram, the design patterns, and a formal
specification of the business rules with lambda calculus and OCL.

### 1. The system and its entities

The system has seven entities. Each of them is an «entity» class in the class diagram and a table in PostgreSQL.
The table shows how the entities are stored, which operation writes them and which queries read them:

| Entity | Meaning | PostgreSQL | Neo4j | Written by | Read by |
|---|---|---|---|---|---|
| Student | person who takes lessons | `student` | node `Student` | sample data | Q1, Q3, Q4; C1, C3 to C6 |
| Teacher | gives lessons at an hourly rate | `teacher` | node `Teacher` | sample data | Q1 to Q4; C1 to C6 |
| Room | where lessons take place | `room` | node `Room` | sample data | Q1, Q5; C1, C6 |
| Lesson | one appointment of a student with a teacher in a room | `lesson` | node `Lesson` with three relationships | `INSERT` by book, `UPDATE` by cancel and complete | Q1 to Q6; C1 to C6 |
| Payment | money received for a lesson | `payment` | property `paidAmount` of `Lesson` | `INSERT` by pay | Q2, Q3; C2, C3 |
| Feedback | rating of a lesson | `feedback` | property `rating` of `Lesson` | sample data | Q2; C2, C5 |
| Notification | e-mail sent about a lesson | `notification` | not in the graph | `INSERT` by book and cancel | |

Lesson is the central entity: it connects a student, a teacher and a room at a given time. A lesson has at most one
payment and at most one feedback, and one or two notifications (the booking e-mail, plus a cancellation e-mail if the
lesson is cancelled).

The application covers the booking process from end to end: viewing the schedule, booking with the availability check,
cancelling, marking a lesson as completed, and paying by card or in cash. The e-mail service and the payment gateway
are simulated by log messages. Students, teachers, rooms and ratings come from the sample data; the web page has no
form for them.

### 2. OPM model

Object-Process Methodology shows objects, processes and states in one kind of diagram:

| Symbol | Meaning |
|---|---|
| green rectangle | object; a shadow marks a physical object, a dashed border an object outside the system |
| blue ellipse | process |
| olive box inside an object | state of the object; a thick border marks the initial state, a double border a final state |
| line with a black circle | agent: a person who carries the process out |
| line with a white circle | instrument: a thing the process needs but does not change |
| arrow | the process creates or changes the object |
| black triangle | the parts of an object |
| letter *c* | condition: the process runs only if the object is in this state, otherwise it is skipped |

![OPM system diagram](diagrams/01_opm_sd.svg)

The system diagram (SD) has one main process, *Lesson Managing*. Students and teachers handle it, it needs a room and
the booking system, and it creates lessons, payments, feedback and notifications.

![OPM diagram SD1, Lesson Managing in-zoomed](diagrams/02_opm_sd1.svg)

SD1 zooms into this process. Time runs from top to bottom, and processes at the same height do not wait for each other.
*Booking* creates a lesson in the initial state *booked*. From there the lesson is either cancelled or completed. Both
are final states: no process changes the state after that. Only a completed lesson can be paid and rated. In OPM a
person can be an agent but not an instrument, so the teacher is linked only to *Completing*, although *Booking* also
checks that the teacher is free.

Every link also has a sentence in the Object-Process Language (OPL), for example:

```text
Lesson can be booked, which is initial, cancelled, which is final, or completed, which is final.
Student handles Booking, Cancelling, Paying, and Rating.
Booking yields Lesson at state booked and Notification.
Cancelling changes Lesson from booked to cancelled and yields Notification.
Paying occurs if Lesson is at state completed, otherwise Paying is skipped.
```

### 3. Class diagram

![Class diagram with the stereotypes boundary, control and entity](diagrams/03_class_diagram.svg)

Every class has one of three stereotypes, which says what role it plays:

| Stereotype | Role | Classes | Code |
|---|---|---|---|
| «boundary» | contact with users and external systems | `WebPage`; `PaymentStrategy` with `CardPayment` and `CashPayment` | `web/index.html`, `app/services.py` |
| «control» | business rules | `BookingService`, `PaymentService` | `app/services.py` |
| «entity» | data that must be kept | `Student`, `Teacher`, `Room`, `Lesson`, `Payment`, `Feedback`, `Notification` | `app/models.py`, `db/01_schema.sql` |

A boundary class never reaches an entity directly. Every request goes through a control class, so the rules are always
applied:

- `BookingService` checks the duration and the start time and that the room, the teacher and the student are free. It
  creates the lesson and its notification, and it changes a booked lesson to cancelled or completed.
- `PaymentService` accepts only a completed lesson that is not paid yet, calculates the amount and hands it to the
  `PaymentStrategy` of the chosen method. A new payment method is a new subclass; `PaymentService` does not change.

The diagram leaves out two technical layers: the REST API (`app/main.py`), through which the web page calls the control
classes, and the repository classes (`app/repositories.py`), through which the control classes load and save the
entities. They are described with the
[component diagram](diagrams/supplementary/README.md#software-architecture-component-diagram).

### 4. Relational database

![Table diagram](diagrams/04_table_diagram.svg)

The table diagram shows the tables of `db/01_schema.sql` with their primary keys (PK), foreign keys (FK) and unique keys
(UK). Each entity class became a table and each association became a foreign key. In `payment` and `feedback` the foreign
key is also unique, which limits a lesson to one payment and one feedback. In `notification` the pair
(`lesson_id`, `type`) is unique, so each type of e-mail is sent once per lesson.

**Normalisation.** To see why the tables are in third normal form (3NF), suppose that everything about a lesson were kept
in one sheet, as in a spreadsheet. The key is `lesson`, and the braces hold a repeating group:

```text
Sheet (lesson, start, duration, status, student name, student e-mail, birth date, teacher name, teacher e-mail,
       hourly rate, room, capacity, amount, method, paid at, rating, comment, {e-mail type, sent at})
```

| Step | Problem in the sheet | Solution |
|---|---|---|
| 1NF | The e-mails are a repeating group, and a full name is not an atomic value. | One row per e-mail with the key (lesson, e-mail type); names are split into first and last name. |
| 2NF | Partial dependencies: only *sent at* depends on the whole key. All other columns depend on the lesson alone, a part of the key. | `notification` becomes a table of its own. |
| 3NF | Transitive dependencies: lesson → student e-mail → student name, birth date; lesson → teacher e-mail → teacher name, hourly rate; lesson → room → capacity. | `student`, `teacher` and `room` become tables; `lesson` keeps only their keys. |
| Optional data | Not against 3NF, but amount, method or rating would stay empty for lessons that are not paid or rated. | `payment` and `feedback` become tables, so their columns can be `NOT NULL`. |

Together with the numeric ids as primary keys, the functional dependencies of the final tables are:

```text
student_id      → first_name, last_name, email, birth_date      email → student_id
teacher_id      → first_name, last_name, email, hourly_rate     email → teacher_id
room_id         → name, capacity                                name → room_id
lesson_id       → student_id, teacher_id, room_id, start_time, duration_min, status
payment_id      → lesson_id, amount, method, paid_at            lesson_id → payment_id
feedback_id     → lesson_id, rating, comment                    lesson_id → feedback_id
notification_id → lesson_id, type, sent_at                      (lesson_id, type) → notification_id
```

In every dependency the left side is a key of its table. No column depends on a part of a key or on a column that is not
a key, so the tables are in 3NF, and in BCNF as well.

**Deliberate decision:** `payment.amount` could be calculated from the hourly rate and the duration, but it is not
redundant. The teacher's rate may change later, and the amount already paid must not change with it. The other way round,
"paid" is not stored in `lesson.status`, because it follows from the row in `payment`.

**Rules enforced by the database:**

- `CHECK` constraints limit the values of durations, statuses, payment methods, ratings, rates, amounts and capacities.
- Three exclusion constraints (`EXCLUDE USING gist`, extension `btree_gist`) forbid overlapping active lessons of one room,
  teacher or student, even if two bookings arrive at the same moment. A lesson occupies the half-open period
  [start, end), so back-to-back lessons are allowed.
- A trigger accepts feedback only for a completed lesson. This rule spans two tables and therefore cannot be a `CHECK`
  constraint.
- The indexes on (`teacher_id`, `start_time`), (`room_id`, `start_time`) and (`student_id`) serve the schedule and
  availability queries.

The names after `OCL` in the comments of the schema refer to the
[OCL constraints](diagrams/supplementary/README.md#formal-specification-with-ocl).

### 5. SQL queries

The queries are in [db/03_queries.sql](db/03_queries.sql) and their complete results in
[db/03_queries_result.txt](db/03_queries_result.txt); how to run them is described under
[SQL queries Q1 to Q6](#sql-queries-q1-to-q6). Each query demonstrates one technique:

| Query | Technique | Question | Result |
|---|---|---|---|
| Q1 | join of 4 tables | next week's schedule, sorted by time and room | 27 lessons |
| Q2 | aggregation with `HAVING` | revenue and average rating of each teacher who earned more than 10,000 CZK | 6 teachers; Jana Mala is first with 40,050 CZK |
| Q3 | `LEFT JOIN` anti-join | completed lessons that are not paid yet | 27 lessons |
| Q4 | CTE with a window function (`RANK() OVER`) | each student's main teacher (most lessons) | 22 rows for 20 students, because two students have two teachers in first place |
| Q5 | `NOT EXISTS` subquery | rooms for three or more people that are free on 2 December 2026, 16:00-17:00 | Room C and Studio |
| Q6 | index and execution plan (`EXPLAIN ANALYZE`) | one teacher's lessons in December | 21 lessons, found through the index on (`teacher_id`, `start_time`) instead of reading the whole table |

These queries only read. The operations of the control classes change the data with the following statements. Each
operation is one transaction, so nothing is saved if a check or a constraint fails:

| Operation | Checks before | Statements that change data |
|---|---|---|
| book | duration and start time are valid; no active lesson of the same room, teacher or student overlaps | `INSERT INTO lesson` with the status `booked`, `INSERT INTO notification` with the type `booking` |
| cancel | the lesson is `booked` and has not started yet | `UPDATE lesson SET status` to `cancelled`, `INSERT INTO notification` with the type `cancellation` |
| complete | the lesson is `booked` and has started | `UPDATE lesson SET status` to `completed` |
| pay | the lesson is `completed` and has no payment | `INSERT INTO payment`, amount = hourly rate × minutes / 60 |

The web page shows the schedule with Q1: `BookingService.schedule()` runs it through `LessonRepository.upcoming()` with the
chosen week. The other operations use the SQLAlchemy classes in `app/models.py`, which write the SQL; for example,
`lesson.teacher.hourly_rate` becomes a `SELECT` on `teacher`.

### 6. Graph database and Cypher queries

![Graph model](diagrams/05_graph_model.svg)

The left side shows the model (`?` marks an optional property), the right side lesson 325 of the sample data. The graph
holds the same data as PostgreSQL (`graph/01_import.cypher`):

- rows of `student`, `teacher`, `room` and `lesson` become nodes, and the three foreign keys of `lesson` become the
  relationships `:BOOKED` (student to lesson), `:WITH` (lesson to teacher) and `:IN` (lesson to room);
- payment and feedback become the optional properties `paidAmount` and `rating` of `Lesson`, because no query has to pass
  through them;
- notifications are not in the graph, because they are only a log;
- lesson times become `localdatetime` values: like `TIMESTAMP` in PostgreSQL they are local school time without a time
  zone.

**Graph normal forms.** The graph is in the third of the four graph normal forms of
[Merunka, Wijekoon and Beránek (2024)](https://doi.org/10.1007/978-3-031-61003-5_21): no node repeats an attribute, the
same data are stored only once, and no node holds data that do not depend on it. For the fourth form, students and
teachers would share a label `Person`, because both have a name.

The queries are in [graph/02_queries.cypher](graph/02_queries.cypher) and their complete results in
[graph/02_queries_result.txt](graph/02_queries_result.txt); how to run them is described under
[Cypher queries C1 to C6](#cypher-queries-c1-to-c6):

| Query | Technique | Question | Result |
|---|---|---|---|
| C1 | one pattern instead of 3 joins | next week's schedule | the same 27 lessons as Q1 |
| C2 | `WITH` for grouping | revenue and average rating of each teacher | the same values as Q2 |
| C3 | missing property | completed lessons that are not paid | the same 27 lessons as Q3 |
| C4 | traversal | students who share a teacher with Anna Novak | 6 students of Jana Mala, 2 of Milan Urban |
| C5 | recommendation over several steps; `WITH DISTINCT` makes every lesson count once in the average | teachers of students who share a teacher with Eva Prochazka, but whom she has never had | Pavel Zeman |
| C6 | shortest path | how Anna Novak and Lukas Fiala are connected | a path of 6 relationships through Jana Mala and Room B |

The comparison of the two databases:

| | PostgreSQL (relational) | Neo4j (graph) |
|---|---|---|
| Relationship | foreign key value, resolved at query time by a join | stored link between two nodes |
| Schema | fixed schema, strong constraints (`CHECK`, foreign keys, `UNIQUE`) | flexible (optional properties), fewer constraints |
| Query language | SQL: sets, joins, `GROUP BY` | Cypher: patterns such as `(a)-[:R]->(b)`, traversals, paths |
| Strong in | transactions, reports (Q2, Q3), integrity | questions over several steps: recommendations (C5), paths (C6) |
| Weak in | paths of variable length (recursive CTEs, many self-joins) | strict integrity rules |
| In this project | main database (bookings, payments) | questions about connections, loaded with the same sample data |

### Known limitations

- Ratings exist only in the database: the API and the web page have no function for entering them, and `app/models.py` has
  no class for `feedback`.
- Q2 and C2 average the ratings of paid lessons only, and C4 and C5 also count cancelled lessons. With the sample data
  this makes no difference: every rated lesson is paid, and leaving out cancelled lessons does not change C4 or C5.
- C6 returns one shortest path; if several paths have the same length, Neo4j may return any of them.

## Containers and credentials

| Container | Image | Role | Port on your machine |
|---|---|---|---|
| `web` | nginx:1.27-alpine | serves `web/index.html` and forwards `/api/` to the API | 8080 |
| `api` | built from `app/` | FastAPI REST API; reads and writes PostgreSQL through SQLAlchemy | none |
| `db` | postgres:16 | relational database, initialised from `db/01_schema.sql` and `db/02_seed.sql` | none |
| `graph` | neo4j:5 | graph database for analytics and recommendations | 7474 (Browser), 7687 (Bolt) |

The credentials are meant for local development only:

| Database | User | Password | Database name |
|---|---|---|---|
| PostgreSQL | `postgres` | `postgres` | `musicschool` |
| Neo4j | `neo4j` | `musicschool` | |

The networks, volumes and the start order are explained with the
[deployment diagram](diagrams/supplementary/README.md#deployment-diagram).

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

## Repository layout

```text
app/                       REST API
  main.py                    endpoints (controllers)
  services.py                business rules: booking, cancelling, completing, paying
  repositories.py            data access
  models.py                  ORM entities
  Dockerfile                 image of the api container
db/                        relational database
  01_schema.sql              tables, constraints and indexes
  02_seed.sql                sample data (generated)
  03_queries.sql             SQL queries Q1 to Q6
  03_queries_result.txt      results of Q1 to Q6
  generate_data.py           generator of the sample data
graph/                     graph database
  01_import.cypher           graph data (generated)
  02_queries.cypher          Cypher queries C1 to C6
  02_queries_result.txt      results of C1 to C6
web/
  index.html                 the web page
  nginx.conf                 web server configuration and /api proxy
diagrams/                  OPM, class, table and graph diagrams: LaTeX sources (.tex) and images (.svg)
  supplementary/             additional UML diagrams and the formal specification
docker-compose.yml         the four containers, their networks and volumes
```

## Diagrams

| Diagram | Image |
|---|---|
| OPM system diagram (SD) | [01_opm_sd.svg](diagrams/01_opm_sd.svg) |
| OPM diagram SD1, *Lesson Managing* in-zoomed | [02_opm_sd1.svg](diagrams/02_opm_sd1.svg) |
| Class diagram with three stereotypes | [03_class_diagram.svg](diagrams/03_class_diagram.svg) |
| Table diagram (PostgreSQL) | [04_table_diagram.svg](diagrams/04_table_diagram.svg) |
| Graph model (Neo4j) | [05_graph_model.svg](diagrams/05_graph_model.svg) |
| Use case, component, activity, state machine and deployment diagram | [supplementary models](diagrams/supplementary/README.md) |

The five main diagrams are drawn in LaTeX with TikZ. To render one again, install a LaTeX distribution
(MiKTeX or TeX Live) and Poppler, which provides `pdftocairo` (MiKTeX already includes it), and run,
for example:

```bash
cd diagrams
pdflatex 01_opm_sd.tex
pdftocairo -svg 01_opm_sd.pdf 01_opm_sd.svg
```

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
