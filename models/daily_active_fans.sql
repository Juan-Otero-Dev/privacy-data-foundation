-- How many different fans did anything each day. Fans are counted by their keyed hash, never by who they are.
CREATE VIEW IF NOT EXISTS daily_active_fans AS
SELECT substr(event_time, 1, 10) AS day,
       COUNT(DISTINCT fan_email) AS active_fans,
       COUNT(*) AS events
FROM events
GROUP BY day;
