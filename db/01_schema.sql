-- Music School Booking System - relational schema (PostgreSQL 16, 3NF)
-- 7 tables, surrogate keys (SERIAL), candidate keys (UNIQUE), domain rules (CHECK), indexes

-- GiST operator classes for plain columns, needed by the exclusion constraints in lesson
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE student (
    student_id  SERIAL PRIMARY KEY,
    first_name  VARCHAR(50)  NOT NULL,
    last_name   VARCHAR(50)  NOT NULL,
    email       VARCHAR(100) NOT NULL UNIQUE,
    birth_date  DATE         NOT NULL
);

CREATE TABLE teacher (
    teacher_id  SERIAL PRIMARY KEY,
    first_name  VARCHAR(50)  NOT NULL,
    last_name   VARCHAR(50)  NOT NULL,
    email       VARCHAR(100) NOT NULL UNIQUE,
    hourly_rate NUMERIC(8,2) NOT NULL CHECK (hourly_rate > 0)                -- OCL positiveRate
);

CREATE TABLE room (
    room_id  SERIAL PRIMARY KEY,
    name     VARCHAR(30) NOT NULL UNIQUE,
    capacity INT         NOT NULL CHECK (capacity > 0)
);

CREATE TABLE lesson (
    lesson_id    SERIAL PRIMARY KEY,
    student_id   INT         NOT NULL REFERENCES student,
    teacher_id   INT         NOT NULL REFERENCES teacher,
    room_id      INT         NOT NULL REFERENCES room,
    start_time   TIMESTAMP   NOT NULL,
    duration_min INT         NOT NULL CHECK (duration_min IN (30, 45, 60, 90)), -- OCL allowedDuration
    status       VARCHAR(10) NOT NULL DEFAULT 'booked'
                 CHECK (status IN ('booked', 'completed', 'cancelled')),
    -- OCL noResourceClash: active lessons of the same room / teacher / student must not overlap.
    -- Exclusion constraints make the database refuse an overlap even when two bookings run at the
    -- same time; the period of a lesson is the half-open range [start, end).
    CONSTRAINT lesson_room_free EXCLUDE USING gist (
        room_id WITH =, tsrange(start_time, start_time + duration_min * INTERVAL '1 minute') WITH &&)
        WHERE (status <> 'cancelled'),
    CONSTRAINT lesson_teacher_free EXCLUDE USING gist (
        teacher_id WITH =, tsrange(start_time, start_time + duration_min * INTERVAL '1 minute') WITH &&)
        WHERE (status <> 'cancelled'),
    CONSTRAINT lesson_student_free EXCLUDE USING gist (
        student_id WITH =, tsrange(start_time, start_time + duration_min * INTERVAL '1 minute') WITH &&)
        WHERE (status <> 'cancelled')
);

-- 1 : 0..1 with lesson (UNIQUE lesson_id); amount is a historical fact (rate may change later)
CREATE TABLE payment (
    payment_id SERIAL PRIMARY KEY,
    lesson_id  INT          NOT NULL UNIQUE REFERENCES lesson,
    amount     NUMERIC(8,2) NOT NULL CHECK (amount > 0),
    method     VARCHAR(10)  NOT NULL CHECK (method IN ('card', 'cash')),
    paid_at    TIMESTAMP    NOT NULL
);

-- 1 : 0..1 with lesson (UNIQUE lesson_id)
CREATE TABLE feedback (
    feedback_id SERIAL PRIMARY KEY,
    lesson_id   INT  NOT NULL UNIQUE REFERENCES lesson,
    rating      INT  NOT NULL CHECK (rating BETWEEN 1 AND 5),                -- OCL ratingRange
    comment     TEXT
);

-- OCL ratedOnlyIfDone: only a completed lesson can be rated
CREATE FUNCTION feedback_only_if_completed() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF (SELECT status FROM lesson WHERE lesson_id = NEW.lesson_id) <> 'completed' THEN
        RAISE EXCEPTION 'only a completed lesson can be rated' USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END
$$;
CREATE TRIGGER feedback_completed BEFORE INSERT OR UPDATE ON feedback
    FOR EACH ROW EXECUTE FUNCTION feedback_only_if_completed();

-- 1 : N with lesson, one e-mail of each type per lesson
CREATE TABLE notification (
    notification_id SERIAL PRIMARY KEY,
    lesson_id       INT         NOT NULL REFERENCES lesson,
    type            VARCHAR(12) NOT NULL CHECK (type IN ('booking', 'cancellation')),
    sent_at         TIMESTAMP   NOT NULL,
    UNIQUE (lesson_id, type)
);

-- schedule and availability queries
CREATE INDEX idx_lesson_teacher_time ON lesson (teacher_id, start_time);
CREATE INDEX idx_lesson_room_time    ON lesson (room_id, start_time);
CREATE INDEX idx_lesson_student      ON lesson (student_id);
