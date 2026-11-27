-- SUNUM: "Her günün en çok yükselen kelimesi" (Öğrenci 3)
-- lift = (kelimenin o günkü payı) / (kelimenin tüm verideki payı)
--   lift = 10 -> kelime o gün normalden 10 kat fazla kullanılmış (olay / trend)
WITH gunluk AS (
    SELECT TO_DATE(created_at) AS gun, kelime, COUNT(*) AS adet
    FROM (SELECT created_at, EXPLODE(tokens) AS kelime FROM tweets)
    GROUP BY TO_DATE(created_at), kelime
),
gun_toplam AS (SELECT gun, SUM(adet) AS gun_adet FROM gunluk GROUP BY gun),
genel      AS (SELECT kelime, SUM(adet) AS genel_adet FROM gunluk GROUP BY kelime),
hepsi      AS (SELECT SUM(adet) AS toplam FROM gunluk),
skorlu AS (
    SELECT g.gun, g.kelime, g.adet,
           ROUND((g.adet / t.gun_adet) / (e.genel_adet / h.toplam), 1) AS lift
    FROM gunluk g
    JOIN gun_toplam t ON g.gun = t.gun
    JOIN genel e      ON g.kelime = e.kelime
    CROSS JOIN hepsi h
    WHERE g.adet >= 30
)
SELECT gun, kelime, adet, lift
FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY gun ORDER BY lift DESC) AS sira FROM skorlu)
WHERE sira = 1
ORDER BY gun
