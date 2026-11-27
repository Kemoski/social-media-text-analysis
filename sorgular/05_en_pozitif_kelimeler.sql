-- SUNUM: "En pozitif kelimeler" grafiği (Öğrenci 3)
-- En az 500 kez geçen kelimeler içinde pozitif tweetlerde geçme oranı en yüksek olanlar
SELECT kelime,
       COUNT(*)             AS frekans,
       ROUND(AVG(label), 3) AS pozitif_orani
FROM (SELECT label, EXPLODE(tokens) AS kelime FROM tweets)
GROUP BY kelime
HAVING COUNT(*) >= 500
ORDER BY pozitif_orani DESC
LIMIT 15
