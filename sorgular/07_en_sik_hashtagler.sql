-- SUNUM: "En popüler hashtagler" grafiği (Öğrenci 3)
SELECT hashtag,
       COUNT(*)             AS frekans,
       ROUND(AVG(label), 3) AS pozitif_orani
FROM (SELECT label, EXPLODE(hashtags) AS hashtag FROM tweets)
WHERE LENGTH(hashtag) > 1
GROUP BY hashtag
ORDER BY frekans DESC
LIMIT 15
