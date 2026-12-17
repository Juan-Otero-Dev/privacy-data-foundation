-- Of the fans who signed up on a day, how many bought something at or after their sign-up.
CREATE VIEW IF NOT EXISTS signup_conversion AS
WITH signups AS (
    SELECT fan_email, MIN(event_time) AS signed_up FROM events WHERE event_type = 'signup' GROUP BY fan_email
),
buyers AS (
    SELECT DISTINCT s.fan_email
    FROM signups s JOIN events e ON e.fan_email = s.fan_email
    WHERE e.event_type = 'purchase' AND e.event_time >= s.signed_up
)
SELECT substr(s.signed_up, 1, 10) AS day,
       COUNT(*) AS signups,
       COUNT(b.fan_email) AS converted,
       ROUND(100.0 * COUNT(b.fan_email) / COUNT(*), 1) AS conversion_pct
FROM signups s LEFT JOIN buyers b ON b.fan_email = s.fan_email
GROUP BY day;
