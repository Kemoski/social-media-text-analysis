-- SUNUM: "En sık 25 kelime" grafiği (Öğrenci 3)
-- EXPLODE: her tweetin token dizisini satırlara açar (1 tweet -> N kelime satırı)
SELECT kelime,
       COUNT(*)              AS frekans,
       SUM(label)            AS pozitif,      -- label: 1 = pozitif, 0 = negatif
       COUNT(*) - SUM(label) AS negatif
FROM (SELECT label, EXPLODE(tokens) AS kelime FROM tweets)
GROUP BY kelime
ORDER BY frekans DESC
LIMIT 25
