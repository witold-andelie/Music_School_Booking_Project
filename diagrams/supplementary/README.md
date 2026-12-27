# Supplementary models

The required models (OPM model, class diagram, table diagram, SQL and Cypher queries) are described in
the [main README](../../README.md). The models in this folder add more detail about the same system:

- [System context: use case diagram](#system-context-use-case-diagram)
- [Software architecture: component diagram](#software-architecture-component-diagram)
- [Booking a lesson: activity diagram](#booking-a-lesson-activity-diagram)
- [Life cycle of a lesson: state machine diagram](#life-cycle-of-a-lesson-state-machine-diagram)
- [Deployment diagram](#deployment-diagram)
- [Formal specification with lambda calculus](#formal-specification-with-lambda-calculus)
- [Formal specification with OCL](#formal-specification-with-ocl)

The component diagram is drawn in LaTeX with TikZ and rendered like the
[main diagrams](../../README.md#diagrams). The other images are made with Graphviz 14
(<https://graphviz.org/download/>). To render one again, run for example
`dot -Tsvg use_case.dot -o use_case.svg` in this folder. Other Graphviz versions may place some nodes
differently.

## System context: use case diagram

![Use case diagram](use_case.svg)

The use case diagram sets the system boundary. Inside it, the system manages lessons, rooms, payments,
feedback and notifications. Outside it are two external systems: the payment gateway (card payments)
and the e-mail service (booking and cancellation confirmations). Three actors use the system:

| Actor | Use cases |
|---|---|
| Student | give feedback, browse teachers, book lesson, pay for lesson, view schedule, cancel lesson |
| Teacher | view schedule, mark lesson completed |
| Administrator | cancel lesson, manage rooms & teachers, view revenue report |

Every booking includes the availability check of the room, the teacher and the student («include»
relationship).

The application implements viewing the schedule, booking with the availability check, cancelling,
marking a lesson as completed, and paying. The revenue report is SQL query Q2 (Cypher query C2).
Feedback exists in the data model and in the sample data, but not in the web page. Browsing teachers and
managing rooms and teachers belong to the use case model only.

## Software architecture: component diagram

![Component diagram](component.svg)

The two packages are the web page and the Booking API. The API provides the interface `REST /api` (the ball),
and the web page uses it. Inside the API there are four layers: controllers, services (business rules),
repositories (data access) and ORM models. The controllers create the repositories and pass them to the
services, so the services contain no SQL and the database can be changed without changing them. Dashed arrows
are the main dependencies.

The application does not use Neo4j. The script `db/generate_data.py` writes the same sample data twice: as
`02_seed.sql` for PostgreSQL and as `01_import.cypher` for Neo4j.

The code uses these design patterns:

| Pattern | Where | Why |
|---|---|---|
| Layers | the whole API | separation of concerns, easier testing and change |
| Service Layer | `BookingService`, `PaymentService` | the business rules are in one place, not in the controllers |
| Repository | `LessonRepository`, `PaymentRepository`, `NotificationRepository` | hides the SQL and the database session from the business logic |
| Strategy | `PaymentStrategy`, `CardPayment`, `CashPayment` | a new payment method is a new class, with no change of `PaymentService` (open/closed principle) |
| Data Mapper (ORM) | SQLAlchemy models in `app/models.py` | maps classes to tables (object-relational mapping) |

## Booking a lesson: activity diagram

![Activity diagram](activity_book_lesson.svg)

The API validates the request (the duration must be 30, 45, 60 or 90 minutes and the start must lie in the
future), checks that the room, the teacher and the student are free, creates the lesson with the status
`booked`, saves a notification and sends a confirmation e-mail. The decision nodes are empty: the conditions
are guards in square brackets on the outgoing arrows. The two failures are different errors: an invalid
request returns 422, and a room, teacher or student that is not free returns 409 with the reason. Each failure
has its own action and final node, because in UML an action with two incoming flows would wait for both (an
implicit join). The three availability checks are independent, so they are modelled as parallel actions (fork
and join).

## Life cycle of a lesson: state machine diagram

![State machine diagram](state_machine_lesson.svg)

A lesson starts in *Booked*. Only a booked lesson can be cancelled or completed: it can be cancelled until
it starts (`[startTime > now]`) and completed once it has started (`[startTime <= now]`). *Completed* is a
composite state: the lesson is *Unpaid* until a payment exists. "Paid" is not stored as a status value but
derived from the existence of a row in `payment`, because storing it twice would create redundancy. The
transition "after 1 year / archive" belongs to the model only; the application does not archive lessons.

## Deployment diagram

![Deployment diagram](deployment.svg)

The deployment diagram uses a UML profile for Docker: the stereotypes «device», «container», «network»,
«volume», «artifact» and «mount», the communication stereotypes «HTTP», «TCP/SQL» and «Bolt/HTTP», and
tagged values in braces (image, ports, env, healthcheck, networks, dependsOn) for the Docker properties that
standard UML does not have. `docker-compose.yml` implements the diagram:

- **Network separation:** `web` and `api` share the network `frontnet`; `api`, `db` and `graph` share the
  network `backnet`. The database is only in `backnet`, so the browser cannot reach PostgreSQL; only the API
  is in both networks.
- **Persistence:** the named volumes `pgdata` and `neo4jdata` keep the data when containers are recreated.
- **Start order:** the API starts only when the database is healthy (`pg_isready` health check).
- **Configuration:** the connection string is passed in the environment variable `DATABASE_URL` (12-factor
  app).
- **Initialisation:** the SQL files mounted into `/docker-entrypoint-initdb.d` create the schema and the data
  on the first start.

## Formal specification with lambda calculus

The key functions are defined as lambda terms:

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
`app/services.py`; the availability check `LessonRepository.overlapping()` applies `overlaps()` to the active
lessons, as `isFree` does. `revenue` corresponds to SQL query Q2: filter = `WHERE` and `JOIN`, map =
`SELECT amount`, fold = `SUM`.

## Formal specification with OCL

The business rules are written as OCL invariants and as pre- and postconditions of the service operations.
Examples from the specification:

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

The correct amount is a postcondition of `pay`, not an invariant of `Payment`. The amount is a historical
fact: it must be correct at the moment of payment and must not change when the teacher's rate changes later,
so an invariant `amount = hourlyRate * durationMin / 60` would be broken by the first change of a rate. The
amount is rounded to 0.01; OCL `round()` rounds halves up, and so does `PaymentService`.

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

In addition, `UNIQUE (lesson_id, type)` in the table `notification` allows only one e-mail of each type per
lesson.

The time rules (`[startTime <= now]`, `mailBeforeLesson`, booking only in the future) compare lesson times
with the school's clock. Lesson times are stored without a time zone as Prague local time, so `now()` in
`app/services.py` returns the current time in Europe/Prague, not the UTC clock of the container.
