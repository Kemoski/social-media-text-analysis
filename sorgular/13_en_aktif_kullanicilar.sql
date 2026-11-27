-- SUNUM: "Kullanıcı analizi" slaytı (Öğrenci 3)
SELECT user                 AS kullanici,
       COUNT(*)             AS tweet_sayisi,
       ROUND(AVG(label), 3) AS pozitif_orani
FROM tweets
GROUP BY user
ORDER BY tweet_sayisi DESC
LIMIT 10
