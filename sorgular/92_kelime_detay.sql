-- SORU-CEVAP: "Bu kelime (ör. farrah) hangi günlerde, hangi tweetlerde geçiyor?"
-- Kullanım:  python src\sql_calistir.py 92_kelime_detay kelime=farrah
SELECT TO_DATE(created_at)  AS gun,
       COUNT(*)             AS adet,
       ROUND(AVG(label), 3) AS pozitif_orani,
       FIRST(text)          AS ornek_tweet
FROM tweets
WHERE ARRAY_CONTAINS(tokens, :kelime)
GROUP BY TO_DATE(created_at)
ORDER BY adet DESC
LIMIT 10
