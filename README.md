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

The system is modelled in six parts: the system context, the software architecture and design
with a formal specification (lambda calculus and OCL), the deployment, and two data models, a
relational database (PostgreSQL) for the daily operation and a graph database (Neo4j) for analytics
and recommendations. The repository contains every model as a diagram, together with the working
application built from the models. The whole system starts with one Docker Compose command. The
methods are described in [Project description and methodology](#project-description-and-methodology).

| Part | Technology |
|---|---|
| Web page | HTML and JavaScript, served by nginx 1.27 |
| REST API | Python 3.12, FastAPI, SQLAlchemy 2.0 (ORM) |
| Relational database | PostgreSQL 16 |
| Graph database | Neo4j 5 |
| Deployment | Docker Compose: 4 containers, 2 networks |

## Contents

- [Quick start](#quick-start)
- [Try it out](#try-it-out)
- [Project description and methodology](#project-description-and-methodology)
  - [1. System context model](#1-system-context-model)
  - [2. Software architecture and design](#2-software-architecture-and-design)
  - [3. Deployment and operation](#3-deployment-and-operation)
  - [4. Relational data model](#4-relational-data-model)
  - [5. SQL queries](#5-sql-queries)
  - [6. Graph data model and Cypher](#6-graph-data-model-and-cypher)
  - [Known limitations](#known-limitations)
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

The project is organised in six parts. Each part applies its own modelling methods and leaves its
artefacts in this repository:

| Part | Methods | Artefacts |
|---|---|---|
| 1. System context model | UML use case diagram, UML domain class diagram (analysis level) | [use case](diagrams/01_use_case.svg) and [domain class](diagrams/02_domain_class.svg) diagrams |
| 2. Software architecture and design | layered architecture, design patterns, UML component, design class, activity and state machine diagrams, lambda calculus, OCL | diagrams [03](diagrams/03_component.svg) to [06](diagrams/06_state_machine_lesson.svg), `app/` |
| 3. Deployment and operation | UML deployment diagram with a UML profile for Docker, Docker Compose, configuration in environment variables (12-factor app) | [deployment diagram](diagrams/07_deployment.svg), `docker-compose.yml` |
| 4. Relational data model | entity-relationship modelling in crow's foot notation, functional dependencies, normalisation up to BCNF, keys, integrity constraints, indexes | [ERD](diagrams/08_erd.svg), `db/01_schema.sql` |
| 5. SQL queries | joins, aggregation, anti-join, CTE with a window function, subquery, index and execution plan | `db/03_queries.sql` |
| 6. Graph data model and Cypher | property graph modelling, Cypher pattern matching, traversals and shortest paths, comparison of the relational and the graph database | [graph model](diagrams/09_graph_model.svg), `graph/` |

### 1. System context model

![Use case diagram](diagrams/01_use_case.svg)

The **use case diagram** sets the system boundary. Inside it, the system manages lessons, rooms,
payments, feedback and notifications. Outside it are two external systems: the payment gateway
(card payments) and the e-mail service (booking and cancellation confirmations). Three actors use
the system:

| Actor | Use cases |
|---|---|
| Student | give feedback, browse teachers, book lesson, pay for lesson, view schedule, cancel lesson |
| Teacher | view schedule, mark lesson completed |
| Administrator | cancel lesson, manage rooms & teachers, view revenue report |

Every booking always includes the availability check of the room, the teacher and the student
(«include» relationship).

The application implements the booking process from end to end: viewing the schedule, booking
with the availability check, cancelling, marking a lesson as completed and paying by card or in
cash, with the e-mail service and the payment gateway simulated by log messages. The revenue
report is SQL query Q2 (Cypher query C2), feedback is part of the data model and of the sample data
(ratings), and browsing teachers and managing rooms and teachers belong to the use case model only.

The **domain class diagram** ([02_domain_class.svg](diagrams/02_domain_class.svg)) shows the key
objects of the problem domain without implementation details: Student, Teacher, Room, Lesson,
Payment, Feedback and Notification. Lesson is the central object: it connects a student, a teacher
and a room at a given time. A lesson has at most one payment and at most one feedback (0..1), and
one or two notifications (the booking e-mail, plus a cancellation e-mail if the lesson is
cancelled).

### 2. Software architecture and design

![Component diagram](diagrams/03_component.svg)

**Layered architecture.** The application consists of the layers presentation (web page), API
controllers, service layer (business rules), repositories (data access), ORM and database. Each
layer depends only on the layer below, so, for example, the database can be changed without
changing the services. Neo4j is filled by an export of the same data (`db/generate_data.py` writes
`graph/01_import.cypher`) and is used for traversal and recommendation queries.

**Design patterns**, shown in the [design class diagram](diagrams/04_design_class.svg):

| Pattern | Where | Why |
|---|---|---|
| Layers | the whole API | separation of concerns, easier testing and change |
| Service Layer | `BookingService`, `PaymentService` | the business rules are in one place, not in the controllers |
| Repository | `LessonRepository`, `PaymentRepository`, `NotificationRepository` | hides SQL and the ORM from the business logic |
| Strategy | `PaymentStrategy`, `CardPayment`, `CashPayment` | a new payment method is a new class, with no change of `PaymentService` (open/closed principle) |
| Data Mapper (ORM) | SQLAlchemy models in `app/models.py` | maps classes to tables (object-relational mapping) |

**Behaviour.** The [activity diagram](diagrams/05_activity_book_lesson.svg) models booking a
lesson: the API validates the request (the duration must be 30, 45, 60 or 90 minutes and the start
must lie in the future), checks that the room, the teacher and the student are free, creates the
lesson with the status `booked`, saves a notification and sends a confirmation e-mail. The two
failures are different errors: an invalid request returns 422, and a room, teacher or student that
is not free returns 409 with the reason. Each failure has its own action and final node, because in
UML an action with two incoming flows would wait for both (an implicit join). The three
availability checks are independent, so they are modelled as parallel actions (fork and join).

![State machine diagram](diagrams/06_state_machine_lesson.svg)

The **state machine diagram** models the life cycle of a lesson. A lesson starts in *Booked*. Only
a booked lesson can be cancelled or completed, and it can be completed only once it has started
(`[startTime <= now]`). *Completed* is a composite state: the lesson is *Unpaid* until a payment
exists. "Paid" is not stored as a status value but derived from the existence of a row in
`payment`, because storing it twice would create redundancy.

**Formal specification with lambda calculus.** The key functions are defined as lambda terms:

```text
price ≡ λr.λd. (r × d) / 60    (r = hourly rate, d = duration in minutes)
overlap ≡ λa.λb. (start a < end b) ∧ (start b < end a)
end ≡ λx. start x + duration x
isFree ≡ λnew.λlessons. not (any (λl. active l ∧ overlap new l) lessons)
revenue ≡ λt.λps. fold (+) 0 (map amount (filter (λp. teacher p = t) ps))
```

β-reduction for a 45-minute lesson with a teacher whose rate is 600 CZK:

```text
(λr.λd. (r × d) / 60) 600 45 →β (λd. (600 × d) / 60) 45 →β (600 × 45) / 60 = 450
```

`price` and `overlap` are implemented as the pure Python functions `price()` and `overlaps()` in
`app/services.py`; the availability check `LessonRepository.overlapping()` applies `overlaps()` to
the active lessons, as `isFree` does. `revenue` corresponds to SQL query Q2: filter = `WHERE` and
`JOIN`, map = `SELECT amount`, fold = `SUM`.

**Formal specification with OCL.** The business rules are written as OCL invariants and as pre- and
postconditions of the service operations. Examples from the specification:

```text
context Lesson
inv noResourceClash: Lesson.allInstances()->forAll(o |
    (o <> self and o.status <> LessonStatus::cancelled
     and self.status <> LessonStatus::cancelled
     and (o.room = self.room or o.teacher = self.teacher
          or o.student = self.student))
    implies (o.endTime() <= self.startTime or self.endTime() <= o.startTime))

context Feedback
inv ratedOnlyIfDone: self.lesson.status = LessonStatus::completed

context PaymentService::pay(l : Lesson, method : String) : Payment
pre: l.status = LessonStatus::completed and l.payment->isEmpty()
post: l.payment = result
      and result.amount = (l.teacher.hourlyRate * l.durationMin / 60 * 100).round() / 100
```

The correct amount is a postcondition of `pay`, not an invariant of `Payment`. The amount is a
historical fact (see [the relational data model](#4-relational-data-model)): it must be correct at
the moment of payment and must not change when the teacher's rate changes later, so an invariant
`amount = hourlyRate * durationMin / 60` would be broken by the first change of a rate. The amount
is rounded to 0.01; OCL `round()` rounds halves up, and so does `PaymentService`.

| Constraint | Rule | Enforced by |
|---|---|---|
| `positiveRate` | a teacher's hourly rate is positive | `CHECK` constraint in the database |
| `allowedDuration` | a lesson lasts 30, 45, 60 or 90 minutes | `CHECK` constraint in the database and `BookingService` |
| `ratingRange` | a rating is between 1 and 5 | `CHECK` constraint in the database |
| `paidOnlyIfDone` | only a completed lesson can have a payment | `PaymentService` |
| postcondition of `pay` | the amount is hourly rate × duration / 60 at the moment of payment, rounded to 0.01 | `PaymentService` |
| `noResourceClash` | active lessons of the same room, teacher or student do not overlap | exclusion constraints `lesson_room_free`, `lesson_teacher_free` and `lesson_student_free` in the database, which hold even for simultaneous bookings; `BookingService` checks first to give a clear message |
| `ratedOnlyIfDone` | only a completed lesson can be rated | trigger `feedback_completed` in the database |
| `cancelMail` | a cancellation e-mail exists only for a cancelled lesson | `BookingService` |
| `mailBeforeLesson` | every e-mail is sent before the lesson starts | `BookingService` |
| pre- and postconditions of `book`, `cancel` and `pay` | for example, a new lesson is `booked` and has a booking e-mail | `BookingService` and `PaymentService` |

In addition, `UNIQUE (lesson_id, type)` in the table `notification` allows only one e-mail of each
type per lesson.

The time rules (`[startTime <= now]`, `mailBeforeLesson`, booking only in the future) compare lesson
times with the school's clock. Lesson times are stored without a time zone as Prague local time, so
`now()` in `app/services.py` returns the current time in Europe/Prague, not the UTC clock of the
container.

### 3. Deployment and operation

![Deployment diagram](diagrams/07_deployment.svg)

The deployment diagram uses a **UML profile for Docker**: the stereotypes «device», «container»,
«network», «volume», «artifact» and «mount», the communication stereotypes «HTTP», «TCP/SQL» and
«Bolt/HTTP», and tagged values in braces (image, ports, env, healthcheck, networks, dependsOn) for
the Docker properties that standard UML does not have. `docker-compose.yml` implements the
diagram:

| Container | Image | Role | Port on your machine |
|---|---|---|---|
| `web` | nginx:1.27-alpine | serves `web/index.html` and forwards `/api/` to the API | 8080 |
| `api` | built from `app/` | FastAPI REST API; reads and writes PostgreSQL through SQLAlchemy | none |
| `db` | postgres:16 | relational database, initialised from `db/01_schema.sql` and `db/02_seed.sql` | none |
| `graph` | neo4j:5 | graph database for analytics and recommendations | 7474 (Browser), 7687 (Bolt) |

Design decisions for the operation:

- **Network separation:** `web` and `api` share the network `frontnet`; `api`, `db` and `graph`
  share the network `backnet`. The database is only in `backnet`, so the browser cannot reach
  PostgreSQL; only the API is in both networks.
- **Persistence:** the named volumes `pgdata` and `neo4jdata` keep the data when containers are
  recreated.
- **Start order:** the API starts only when the database is healthy (`pg_isready` health check).
- **Configuration:** the connection string is passed in the environment variable `DATABASE_URL`
  (12-factor app).
- **Initialisation:** the SQL files mounted into `/docker-entrypoint-initdb.d` create the schema
  and the data on the first start.

The credentials are meant for local development only:

| Database | User | Password | Database name |
|---|---|---|---|
| PostgreSQL | `postgres` | `postgres` | `musicschool` |
| Neo4j | `neo4j` | `musicschool` | |

### 4. Relational data model

![Entity-relationship diagram](diagrams/08_erd.svg)

The entity-relationship diagram in crow's foot notation defines seven tables: `student`,
`teacher`, `room`, `lesson`, `payment`, `feedback` and `notification`. The design is justified
with functional dependencies and normal forms. The main functional dependencies are:

```text
student_id      → first_name, last_name, email, birth_date      email → student_id (candidate key)
teacher_id      → first_name, last_name, email, hourly_rate
room_id         → name, capacity                                 name → room_id
lesson_id       → student_id, teacher_id, room_id, start_time, duration_min, status
payment_id      → lesson_id, amount, method, paid_at             lesson_id → payment_id (UNIQUE)
feedback_id     → lesson_id, rating, comment                     lesson_id → feedback_id (UNIQUE)
notification_id → lesson_id, type, sent_at                       (lesson_id, type) → notification_id (UNIQUE)
```

| Normal form | Why the schema satisfies it |
|---|---|
| 1NF | All values are atomic: for example, the e-mails sent about a lesson are not a list inside `lesson` but separate rows in `notification`. |
| 2NF | All primary keys have one column, so no attribute can depend on only a part of a key. In `notification`, `sent_at` depends on the whole composite candidate key (`lesson_id`, `type`), not only on `lesson_id`. |
| 3NF | There are no transitive dependencies: for example, the teacher's `hourly_rate` is stored only in `teacher`, not in `lesson` (`lesson_id → teacher_id → hourly_rate` would be transitive). The payment status is not stored in `lesson`. |
| BCNF | Every determinant is a candidate key: the ids, the e-mails, the room name, `lesson_id` in `payment` and `feedback`, and (`lesson_id`, `type`) in `notification`. |

**Deliberate decision:** `payment.amount` is stored although it can be calculated from rate ×
duration. It is not redundancy but a historical fact: when the teacher's rate changes later, the
amount paid must stay the same.

**Keys and integrity:** surrogate primary keys (`SERIAL`); natural candidate keys protected by
`UNIQUE`; `UNIQUE` on `payment.lesson_id` and `feedback.lesson_id` implements the 1 : 0..1
cardinality; `notification` is 1 : N (one lesson, several e-mails); `CHECK` constraints protect the
domains. Three exclusion constraints (`EXCLUDE USING gist`, extension `btree_gist`) forbid
overlapping active lessons of one room, teacher or student, using the half-open period
`tsrange(start_time, start_time + duration_min minutes)`, so back-to-back lessons are allowed. A
trigger allows feedback only for a completed lesson, a rule that spans two tables and therefore
cannot be a `CHECK` constraint. The indexes on (`teacher_id`, `start_time`), (`room_id`, `start_time`) and (`student_id`)
serve the schedule and availability queries.

### 5. SQL queries

Each of the six queries in `db/03_queries.sql` demonstrates one technique; how to run them is
described under [SQL queries Q1 to Q6](#sql-queries-q1-to-q6).

| Query | Technique | Question |
|---|---|---|
| Q1 | join of 4 tables | next week's schedule, sorted by time and room |
| Q2 | aggregation with `HAVING` | revenue and average rating per teacher |
| Q3 | `LEFT JOIN` anti-join | completed lessons that are not paid yet |
| Q4 | CTE with a window function (`RANK() OVER`) | each student's main teacher (most lessons), sorted by lessons and student; a student with a tie has two main teachers, which is why there are 22 rows for 20 students |
| Q5 | `NOT EXISTS` subquery | rooms for 3+ people that are free on 2026-12-02 at 16:00-17:00, sorted by name |
| Q6 | index and execution plan (`EXPLAIN ANALYZE`) | one teacher's lessons in December (`>= '2026-12-01'` and `< '2027-01-01'`, so the whole of 31 December counts) |

Q6 shows that the planner uses the composite index (`teacher_id`, `start_time`) instead of reading
the whole table (sequential scan). The index is a B-tree, so an equality on the first column and a
range on the second column can be found directly; a table with only a few rows would be read
sequentially, because that is cheaper.

In the application the same data are accessed through the SQLAlchemy classes in `app/models.py`;
for example, `lesson.teacher.hourly_rate` is translated by the ORM into a join or an extra `SELECT`.
Q1 is used in `LessonRepository.upcoming()` as plain SQL.

### 6. Graph data model and Cypher

![Graph data model](diagrams/09_graph_model.svg)

The graph holds the same data as PostgreSQL (`graph/01_import.cypher`), mapped by three rules:

- rows of `lesson` become `Lesson` nodes, and foreign keys become relationships: `:BOOKED`
  (student to lesson), `:WITH` (lesson to teacher) and `:IN` (lesson to room);
- payment and feedback (1 : 0..1) become the optional properties `paidAmount` and `rating` of
  `Lesson`, because a graph does not need separate nodes for data that is never traversed;
- notifications are not imported, because they are only an operational log;
- lesson times become `localdatetime` values: like `TIMESTAMP` in PostgreSQL they are local school
  time without a time zone.

The six queries in `graph/02_queries.cypher`:

| Query | Technique | Question |
|---|---|---|
| C1 | pattern matching instead of 3 joins; same result and order as Q1 | next week's schedule |
| C2 | same result as Q2 | revenue and average rating per teacher |
| C3 | same result as Q3 | completed lessons that are not paid |
| C4 | traversal (2 hops) | students who share a teacher with Anna Novak (sorted lists) |
| C5 | recommendation (multi-hop); `WITH DISTINCT` before the aggregation, so that every lesson counts once in the average | teachers of Eva's classmates whom Eva has never had |
| C6 | shortest path | the shortest path between two students through shared teachers and lessons |

The comparison of the two databases:

| | PostgreSQL (relational) | Neo4j (graph) |
|---|---|---|
| Relationship | foreign key value, resolved at query time by a join | stored physical link between nodes (index-free adjacency) |
| Schema | fixed schema, strong constraints (`CHECK`, foreign keys, `UNIQUE`) | flexible (optional properties), fewer constraints |
| Query language | SQL: sets, joins, `GROUP BY` | Cypher: patterns such as `(a)-[:R]->(b)`, traversals, paths |
| Strong in | transactions, aggregation, reports (Q2, Q3), integrity | multi-hop questions: recommendations (C5), paths (C6) |
| Weak in | variable-length paths (recursive CTEs, many self-joins) | large aggregations, strict integrity rules |
| In this project | main operational database (booking, payments) | analytics and recommendations, filled by an export |

For example, C1 and Q1 give the same schedule: SQL needs 3 joins, while Cypher describes one
pattern. C6, the shortest path between two students, would need a recursive CTE in SQL.

### Known limitations

- The design class diagram does not show `LessonRepository.upcoming()`, which runs the schedule
  query (Q1) for the web page.
- The transition "after 1 year / archive" of the state machine is part of the model only; the
  application does not archive lessons.
- Q2 and C2 average the ratings of paid lessons only, and C4 and C5 also count cancelled lessons.
  With the sample data this makes no difference: every rated lesson is paid, and leaving out
  cancelled lessons does not change C4 or C5.
- C6 returns one shortest path; if several paths have the same length, Neo4j may return any of
  them.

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
