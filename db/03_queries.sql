-- Music School Booking System - SQL queries over the relational database (section 5)
-- docker compose exec -T db psql -U postgres -d musicschool < db/03_queries.sql

-- Q1 JOIN of 4 tables: next week's schedule
SELECT l.start_time, s.first_name || ' ' || s.last_name AS student,
       t.last_name AS teacher, r.name AS room, l.duration_min AS min
FROM lesson l
JOIN student s ON s.student_id = l.student_id
JOIN teacher t ON t.teacher_id = l.teacher_id
JOIN room    r ON r.room_id    = l.room_id
WHERE l.status = 'booked'
  AND l.start_time >= '2026-11-24' AND l.start_time < '2026-12-01'
ORDER BY l.start_time, r.name;

-- Q2 Aggregation + HAVING: revenue and average rating per teacher
SELECT t.first_name || ' ' || t.last_name AS teacher,
       COUNT(p.payment_id)        AS paid_lessons,
       SUM(p.amount)              AS revenue_czk,
       ROUND(AVG(f.rating), 2)    AS avg_rating
FROM teacher t
JOIN lesson  l ON l.teacher_id = t.teacher_id
JOIN payment p ON p.lesson_id  = l.lesson_id
LEFT JOIN feedback f ON f.lesson_id = l.lesson_id
GROUP BY t.teacher_id, t.first_name, t.last_name
HAVING SUM(p.amount) > 10000
ORDER BY revenue_czk DESC;

-- Q3 LEFT JOIN anti-join: completed lessons that are not paid yet
SELECT l.lesson_id, s.email, l.start_time::date AS lesson_date,
       ROUND(t.hourly_rate * l.duration_min / 60, 2) AS amount_due
FROM lesson l
JOIN student s ON s.student_id = l.student_id
JOIN teacher t ON t.teacher_id = l.teacher_id
LEFT JOIN payment p ON p.lesson_id = l.lesson_id
WHERE l.status = 'completed' AND p.payment_id IS NULL
ORDER BY l.start_time;

-- Q4 CTE + window function: each student's main teacher (most lessons)
WITH counts AS (
    SELECT l.student_id, l.teacher_id, COUNT(*) AS lessons,
           RANK() OVER (PARTITION BY l.student_id ORDER BY COUNT(*) DESC) AS rnk
    FROM lesson l
    WHERE l.status <> 'cancelled'
    GROUP BY l.student_id, l.teacher_id
)
SELECT s.first_name || ' ' || s.last_name AS student, t.last_name AS main_teacher, c.lessons
FROM counts c
JOIN student s ON s.student_id = c.student_id
JOIN teacher t ON t.teacher_id = c.teacher_id
WHERE c.rnk = 1
ORDER BY c.lessons DESC, student;

-- Q5 NOT EXISTS subquery: rooms for 3+ people that are free on 2026-12-02 at 16:00-17:00
SELECT r.name, r.capacity
FROM room r
WHERE r.capacity >= 3
  AND NOT EXISTS (
      SELECT 1 FROM lesson l
      WHERE l.room_id = r.room_id
        AND l.status <> 'cancelled'
        AND l.start_time < TIMESTAMP '2026-12-02 17:00'
        AND l.start_time + l.duration_min * INTERVAL '1 minute' > TIMESTAMP '2026-12-02 16:00')
ORDER BY r.name;

-- Q6 Index + execution plan: one teacher's lessons in December
EXPLAIN ANALYZE
SELECT lesson_id, start_time FROM lesson
WHERE teacher_id = 1 AND start_time >= '2026-12-01' AND start_time < '2027-01-01';
