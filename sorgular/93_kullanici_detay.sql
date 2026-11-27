-- SORU-CEVAP: "Bu kullanıcı neler yazmış?"
-- Kullanım:  python src\sql_calistir.py 93_kullanici_detay kullanici=lost_dog
SELECT created_at,
       CASE WHEN label = 1 THEN 'pozitif' ELSE 'negatif' END AS duygu,
       text
FROM tweets
WHERE user = :kullanici
ORDER BY created_at
LIMIT 20
