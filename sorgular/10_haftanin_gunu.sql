-- SUNUM: "Haftanın gününe göre" grafiği
-- DAYOFWEEK: 1 = Pazar, 2 = Pazartesi, ... 7 = Cumartesi
SELECT DAYOFWEEK(created_at)        AS gun_no,
       DATE_FORMAT(created_at, 'E') AS gun,
       COUNT(*)                     AS tweet_sayisi,
       ROUND(AVG(label), 3)         AS pozitif_orani
FROM tweets
GROUP BY DAYOFWEEK(created_at), DATE_FORMAT(created_at, 'E')
ORDER BY gun_no
