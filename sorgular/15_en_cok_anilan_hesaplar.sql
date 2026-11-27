-- SUNUM: "En çok @mention edilen hesaplar" (Öğrenci 3)
SELECT hesap, COUNT(*) AS anilma
FROM (SELECT EXPLODE(mentions) AS hesap FROM tweets)
GROUP BY hesap
ORDER BY anilma DESC
LIMIT 10
