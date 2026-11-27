-- SUNUM: "Kullanıcılar kaç tweet atıyor?" grafiği (Öğrenci 3)
WITH kullanici AS (
    SELECT user, COUNT(*) AS tweet_sayisi FROM tweets GROUP BY user
)
SELECT CASE WHEN tweet_sayisi = 1   THEN '1 tweet'
            WHEN tweet_sayisi <= 5  THEN '2-5 tweet'
            WHEN tweet_sayisi <= 20 THEN '6-20 tweet'
            ELSE '20+ tweet' END AS grup,
       COUNT(*)                  AS kullanici_sayisi,
       SUM(tweet_sayisi)         AS toplam_tweet
FROM kullanici
GROUP BY 1
ORDER BY MIN(tweet_sayisi)
