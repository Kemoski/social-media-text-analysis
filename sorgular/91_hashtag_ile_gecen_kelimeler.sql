-- SORU-CEVAP: "Bu hashtag ne anlama geliyor?" -> onunla birlikte en sık geçen kelimeler
-- Kullanım:  python src\sql_calistir.py 91_hashtag_ile_gecen_kelimeler hashtag=squarespace
SELECT kelime, COUNT(*) AS adet
FROM (SELECT EXPLODE(tokens) AS kelime FROM tweets WHERE ARRAY_CONTAINS(hashtags, :hashtag))
WHERE kelime <> :hashtag
GROUP BY kelime
ORDER BY adet DESC
LIMIT 15
