-- SUNUM: "Saate göre" grafiği (saatler UTC)
SELECT HOUR(created_at)     AS saat,
       COUNT(*)             AS tweet_sayisi,
       ROUND(AVG(label), 3) AS pozitif_orani
FROM tweets
GROUP BY HOUR(created_at)
ORDER BY saat
