-- SORU-CEVAP: "Bu hashtagin (ör. fb) içinde hangi tweetler var?"
-- Kullanım:  python src\sql_calistir.py 90_hashtag_detay hashtag=fb
-- :hashtag -> komut satırından verilen değerle doldurulur (Spark parametreli sorgu)
SELECT user, created_at,
       CASE WHEN label = 1 THEN 'pozitif' ELSE 'negatif' END AS duygu,
       text
FROM tweets
WHERE ARRAY_CONTAINS(hashtags, :hashtag)
ORDER BY created_at
LIMIT 20
