-- SUNUM: "Günlük tweet hacmi ve duygu" grafiği (Öğrenci 3 hesaplar, Öğrenci 5 çizer)
SELECT TO_DATE(created_at)  AS gun,
       COUNT(*)             AS tweet_sayisi,
       ROUND(AVG(label), 3) AS pozitif_orani,
       COUNT(DISTINCT user) AS aktif_kullanici
FROM tweets
GROUP BY TO_DATE(created_at)
ORDER BY gun
