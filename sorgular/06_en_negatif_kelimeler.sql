-- SUNUM: "En negatif kelimeler" grafiği (Öğrenci 3)
SELECT kelime,
       COUNT(*)                 AS frekans,
       ROUND(1 - AVG(label), 3) AS negatif_orani
FROM (SELECT label, EXPLODE(tokens) AS kelime FROM tweets)
GROUP BY kelime
HAVING COUNT(*) >= 500
ORDER BY negatif_orani DESC
LIMIT 15
