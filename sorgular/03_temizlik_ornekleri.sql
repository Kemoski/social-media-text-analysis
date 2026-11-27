-- SUNUM: "Ön işleme" slaytı (Öğrenci 2) — tweetlerin temizlik öncesi / sonrası hali
-- tokens bir dizi (array); CONCAT_WS ile okunur hale getiriyoruz
SELECT text                       AS ham_tweet,
       clean_text                 AS temiz_metin,
       CONCAT_WS(' ', tokens)     AS tokenlar
FROM tweets
WHERE id IN (1467810369, 1467810672, 1467811372, 1467862313, 1468099023)
