-- SUNUM: "Etiket mi, model mi?" grafiği (Öğrenci 5)
-- Etiketlere göre ve modelin tahminine göre günlük pozitif oranı
SELECT TO_DATE(created_at)       AS gun,
       COUNT(*)                  AS tweet_sayisi,
       ROUND(AVG(label), 3)      AS etiket_pozitif_orani,
       ROUND(AVG(prediction), 3) AS tahmin_pozitif_orani
FROM tahminler
GROUP BY TO_DATE(created_at)
HAVING COUNT(*) >= 100
ORDER BY gun
