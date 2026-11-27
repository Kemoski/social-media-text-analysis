-- SUNUM: "Hashtaglerin günlük seyri" grafiği (Öğrenci 5)
-- En popüler 6 hashtagin her gün kaç kez kullanıldığı
WITH populer AS (
    SELECT hashtag
    FROM (SELECT EXPLODE(hashtags) AS hashtag FROM tweets)
    WHERE LENGTH(hashtag) > 1
    GROUP BY hashtag
    ORDER BY COUNT(*) DESC
    LIMIT 6
)
SELECT TO_DATE(t.created_at) AS gun, t.hashtag, COUNT(*) AS kullanim
FROM (SELECT created_at, EXPLODE(hashtags) AS hashtag FROM tweets) t
JOIN populer p ON t.hashtag = p.hashtag
GROUP BY TO_DATE(t.created_at), t.hashtag
ORDER BY gun, t.hashtag
