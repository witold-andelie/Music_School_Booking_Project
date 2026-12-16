// Music School Booking System - Cypher queries over the graph database (section 6)
// run graph/01_import.cypher first

// C1 (same as SQL Q1) next week's schedule - pattern matching instead of 3 JOINs
MATCH (s:Student)-[:BOOKED]->(l:Lesson {status:'booked'})-[:WITH]->(t:Teacher),
      (l)-[:IN]->(r:Room)
WHERE l.start >= localdatetime('2026-11-24T00:00') AND l.start < localdatetime('2026-12-01T00:00')
RETURN l.start AS start, s.name AS student, t.name AS teacher, r.name AS room
ORDER BY start, room;

// C2 (same as SQL Q2) revenue and average rating per teacher
MATCH (l:Lesson)-[:WITH]->(t:Teacher)
WHERE l.paidAmount IS NOT NULL
WITH t, count(l) AS paidLessons, sum(l.paidAmount) AS revenue, avg(l.rating) AS avgRating
WHERE revenue > 10000
RETURN t.name AS teacher, paidLessons, revenue, round(avgRating, 2) AS avgRating
ORDER BY revenue DESC;

// C3 (same as SQL Q3) completed lessons that are not paid
MATCH (s:Student)-[:BOOKED]->(l:Lesson {status:'completed'})-[:WITH]->(t:Teacher)
WHERE l.paidAmount IS NULL
RETURN l.id AS lesson, s.name AS student, date(l.start) AS lessonDate,
       t.hourlyRate * l.durationMin / 60.0 AS amountDue
ORDER BY lessonDate, lesson;

// C4 traversal (2 hops): students who share a teacher with Anna Novak
MATCH (anna:Student {name:'Anna Novak'})-[:BOOKED]->(:Lesson)-[:WITH]->(t:Teacher)
      <-[:WITH]-(:Lesson)<-[:BOOKED]-(other:Student)
WHERE other <> anna
WITH DISTINCT t, other
ORDER BY other.name
RETURN t.name AS teacher, collect(other.name) AS classmates
ORDER BY teacher;

// C5 recommendation (multi-hop): teachers of Eva's classmates whom Eva has never had
MATCH (eva:Student {name:'Eva Prochazka'})-[:BOOKED]->(:Lesson)-[:WITH]->(t:Teacher)
      <-[:WITH]-(:Lesson)<-[:BOOKED]-(other:Student)-[:BOOKED]->(l:Lesson)-[:WITH]->(rec:Teacher)
WHERE other <> eva
  AND NOT EXISTS { (eva)-[:BOOKED]->(:Lesson)-[:WITH]->(rec) }
WITH DISTINCT rec, other, l
RETURN rec.name AS recommendedTeacher, count(DISTINCT other) AS students,
       round(avg(l.rating), 2) AS avgRating
ORDER BY students DESC, recommendedTeacher;

// C6 shortest path between two students through shared teachers/lessons
MATCH p = shortestPath((a:Student {name:'Anna Novak'})-[*..16]-(b:Student {name:'Lukas Fiala'}))
RETURN [n IN nodes(p) | coalesce(n.name, 'Lesson ' + toString(n.id))] AS path;
